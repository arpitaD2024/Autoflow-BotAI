# AutoFlow AI — Autonomous Multi-Agent Workflow Orchestration Engine

## Overview
AutoFlow AI is a real-time autonomous multi-agent system that simulates an enterprise "Invoice Processing" workflow. AI agents observe metrics, detect anomalies (via a PyTorch LSTM Autoencoder), make decisions using Google Gemini AI, and self-correct failures using an OODA loop (Observe-Orient-Decide-Act).

Built for the Economic Times Hackathon under the "Agentic AI" track.

## Architecture

- **Frontend**: React 19 + Vite (port 5000), Tailwind CSS, Framer Motion, Recharts, D3.js, Socket.io-client
- **Backend**: Python FastAPI + Uvicorn (port 8000), WebSockets for real-time telemetry
- **AI/ML**: Google Gemini 1.5 Flash (reasoning), PyTorch LSTM Autoencoder (anomaly detection), Scikit-learn

## Project Structure

```
.
├── backend/                  # Python FastAPI backend
│   ├── agents/               # AI agent logic
│   ├── central_controller/   # OODA loop orchestration (gc_core.py)
│   ├── mininet_integration/  # Simulated network/workflow metrics
│   ├── ml/                   # PyTorch LSTM Autoencoder pipeline
│   ├── app.py                # FastAPI entry point + WebSocket
│   ├── config.py             # Server config, SLA thresholds, simulation settings
│   └── requirements.txt      # Python dependencies
├── frontend/                 # React frontend
│   ├── src/
│   │   ├── components/       # Dashboard, Chatbot, Visualizers
│   │   ├── services/         # API and WebSocket client
│   │   ├── App.js            # Main React component
│   │   └── index.js          # React entry point
├── dist/                     # Built frontend (served by backend in production)
├── vite.config.js            # Vite dev config (port 5000, proxies /api and /ws to port 8000)
└── package.json              # Root scripts + Node dependencies
```

## Running the App

Two workflows run in parallel:
- **Backend** — `cd backend && python app.py` (port 8000)
- **Start application** — `npm run dev` (port 5000, proxies API/WS to backend)

## Environment Variables / Secrets

- `GEMINI_API_KEY` — Required for Gemini AI. Set in Replit Secrets.

## Deployment

- **Target**: VM (always-running, needed for in-memory state and WebSocket connections)
- **Build**: `npm run build` (compiles React frontend into `dist/`)
- **Run**: `cd backend && python app.py` (serves both API and built frontend static files)
