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


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/api/audit_trail")
async def get_audit_trail():
    audit_data = getattr(app.state, "audit_trail", None)
    return audit_data[-50:] if isinstance(audit_data, list) else []


@app.post("/api/inject_workflow_anomaly")
async def inject_workflow_anomaly(request: AnomalyRequest):
    workflow_orchestrator.inject_anomaly(request.type)
    return {"status": "success", "injected": request.type}


@app.post("/api/chat")
@app.post("/api/agent/chat")
async def chat(request: ChatRequest):
    audit_data = getattr(app.state, "audit_trail", []) or []
    question = request.question.strip().lower()

    def format_event(event):
        event_name = str(event.get("event", "Unknown"))
        status = str(event.get("status", "unknown"))
        detail = str(event.get("detail", event.get("message", "")))
        return f"{event_name} (status: {status}){f' - {detail}' if detail else ''}"

    if "sla" in question:
        sla_events = [e for e in audit_data if "sla" in str(e.get("event", "")).lower() or "breach" in str(e.get("event", "")).lower() or "sla" in str(e.get("status", "")).lower()]
        if sla_events:
            latest = sla_events[-1]
            answer = (
                f"The most recent SLA event is '{latest.get('event', 'Unknown')}'. "
                f"Current status is '{latest.get('status', 'unknown')}'. "
                f"Details: {latest.get('detail', latest.get('message', 'No additional details available.'))}"
            )
        else:
            recent = audit_data[-3:]
            event_summary = " ".join([format_event(event) for event in recent]) if recent else "No audit events are available yet."
            answer = f"I don't see any SLA-specific audit events. Recent activity: {event_summary}"
    else:
        recent = audit_data[-5:]
        if not recent:
            answer = "The audit trail is currently empty, so I can’t provide workflow details yet."
        else:
            summary_lines = "\n".join([format_event(event) for event in recent])
            answer = (
                "Here is the latest workflow audit trail summary:\n"
                f"{summary_lines}\n\n"
                "Ask me specifically about SLA status if you want the current contractual health." 
            )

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
