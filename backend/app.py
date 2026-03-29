import asyncio
import json
import os
import sys
import time
from contextlib import asynccontextmanager

import google.generativeai as genai
from fastapi import Body, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from central_controller.gc_core import workflow_orchestrator
from config import PORT, HOST, SIMULATION_INTERVAL_SEC

# Configure Gemini
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
model = genai.GenerativeModel('gemini-1.5-flash')


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.audit_trail = []
    app.state.approval_queue = []
    print("Starting AutoFlow AI Orchestration...")

    try:
        app.state.audit_trail.append({"event": "Startup", "status": "Success"})
        asyncio.create_task(simulation_loop())
        print("Backend is ready.")
    except Exception as e:
        print(f"Workflow Orchestration Error: {e}")
        app.state.audit_trail = [{"event": "Startup", "status": "Failed", "error": str(e)}]

    yield
    print("Shutting down...")


app = FastAPI(lifespan=lifespan)

# CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnomalyRequest(BaseModel):
    type: str

class ChatRequest(BaseModel):
    question: str

class ApprovalRequest(BaseModel):
    id: int
    approve: bool
    reason: str = ""


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/api/audit_trail")
async def get_audit_trail():
    audit_data = getattr(app.state, "audit_trail", None)
    return audit_data[-50:] if isinstance(audit_data, list) else []


@app.get("/api/approval_queue")
async def get_approval_queue():
    queue = getattr(app.state, "approval_queue", [])
    return queue


@app.post("/api/inject_workflow_anomaly")
async def inject_workflow_anomaly(request: AnomalyRequest):
    workflow_orchestrator.inject_anomaly(request.type)
    return {"status": "success", "injected": request.type}


@app.post("/api/approve")
async def approve_intervention(request: ApprovalRequest):
    queue = getattr(app.state, "approval_queue", [])
    if 0 <= request.id < len(queue):
        queue[request.id]["approved"] = request.approve
        queue[request.id]["reason"] = request.reason
        queue[request.id]["timestamp"] = time.strftime("%H:%M:%S")
        app.state.approval_queue = queue
        return {"status": "approved", "id": request.id}
    return {"status": "error", "message": "Invalid ID"}


@app.post("/api/chat")
@app.post("/api/agent/chat")
async def chat(request: ChatRequest):
    audit_data = getattr(app.state, "audit_trail", []) or []
    queue = getattr(app.state, "approval_queue", [])

    def get_status_summary():
        recent = audit_data[-1:] if audit_data else []
        if not recent:
            return "System stable."
        if recent[0].get("status") == "success":
            return "System stable."
        return "I just optimized a node."

    recent = audit_data[-10:]
    summary = "\n".join([format_event(e) for e in recent])

    prompt = f"""You are AutoFlow AI agent.

Recent audit:
{summary}

Pending approvals: {len(queue)}

User: {request.question}

Respond naturally. Greet for hi/hello. Suggest 'inject delay' or 'check SLA'. For approvals, say 'pending human review'."""

    try:
        response = model.generate_content(prompt)
        answer = response.text.strip()
    except Exception as e:
        answer = f"Hi! Workflows {'healthy' if 'success' in summary else 'active (check terminal for reassignments)'}. Audit:\n{summary[:300]}..."

    return {"answer": answer}


# WebSocket for real-time telemetry
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                pass


manager = ConnectionManager()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# Background task to run the simulation loop
async def simulation_loop():
    while True:
        try:
            result = workflow_orchestrator.run_cycle()
            if not isinstance(result, dict):
                result = {}

            result = {
                "metrics": [],
                "topology": {"steps": [], "transitions": []},
                "anomalies": [],
                "report": {},
                "audit_trail": [],
                **result,
            }

            if isinstance(result.get("audit_trail"), list):
                app.state.audit_trail.extend(result["audit_trail"][-1:])
                if len(app.state.audit_trail) > 100:
                    del app.state.audit_trail[:-100]

            await manager.broadcast(json.dumps(result))

        except Exception as e:
            print(f"Workflow Orchestration Error: {e}")

        await asyncio.sleep(SIMULATION_INTERVAL_SEC)


# Serve static files from the frontend build directory
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONTEND_DIST = os.path.join(ROOT_DIR, "dist")
if os.path.exists(FRONTEND_DIST):
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=HOST, port=PORT)
