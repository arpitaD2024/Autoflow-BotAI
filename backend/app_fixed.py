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

# Pass full audit trail to Gemini for intelligent responses
    recent_audits = audit_data[-5:]
    audit_text = "\n".join([f"- {a.get('event', 'Event')} ({a.get('status', 'unknown')}): {a.get('summary', 'No summary')}" for a in recent_audits])
    
    prompt = f"""You are AutoFlow AI agent.

Recent audits:
{audit_text}

Pending: {len(queue)} approvals.

Q: {request.question}

Rules:
- Hi/hello: Greet + status.
- Math: Answer + 'Network stable'.
- Summary: Audit details.
- Suggest inject anomaly.
- Concise."""

    try:
        response = model.generate_content(prompt)
        answer = response.text.strip()
    except Exception as e:
        status = "healthy" if recent_audits and any("success" in str(a).lower() for a in recent_audits) else "active"
        answer = f"Re: '{request.question}' - System {status}. Audits:\n{audit_text[:250]}...\n(Tip: inject delay/failure or ask status.)"
        print(f"Chat fallback used (Gemini error): {e}")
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

            # Fix scope issues - use workflow_orchestrator properties
            result = {
                "metrics": result.get('metrics', []),
                "topology": workflow_orchestrator.topology,
                "anomalies": result.get('anomalies', []),
                "report": result.get('report', {}),
                "pending_actions": workflow_orchestrator.approval_queue,
                "audit_trail": workflow_orchestrator.audit_trail[-5:],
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
