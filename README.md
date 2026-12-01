# AutoFlow AI
### Multi-Agent Workflow Orchestration for Enterprise Operations

AutoFlow AI is a multi-agent system built to monitor enterprise workflows, detect failures, and handle recovery actions with minimal manual intervention. The project uses an invoice-processing workflow to demonstrate how agents can coordinate, identify delays, make decisions, and execute corrective actions while keeping humans involved in high-risk decisions.

## Overview

The system combines workflow monitoring, ML-based anomaly detection, LLM-assisted decision-making, and automated recovery within an OODA (Observe, Orient, Decide, Act) loop.

Key capabilities:
- Monitor workflow execution and performance metrics in real time.
- Detect delays, failures, and abnormal workload patterns using an LSTM autoencoder.
- Analyze detected issues and determine appropriate recovery actions.
- Automatically reassign tasks or escalate issues when required.
- Route high-risk decisions through a human approval queue.
- Maintain an audit log of decisions, actions, and confidence scores.

## Architecture

The system consists of five agents working together:

| Agent | Responsibility |
|---|---|
| Observer | Collects workflow metrics and monitors execution |
| Analyzer | Detects anomalies using an LSTM-based model |
| Decision | Evaluates anomalies, determines severity, and recommends actions |
| Executor | Performs actions such as reassignment and escalation |
| Audit | Records decisions and actions for traceability |

The agents operate through an OODA loop. Workflow events are observed, analyzed, evaluated, and acted upon. Updates are streamed to the dashboard, where users can monitor execution and approve actions requiring human intervention.

## Workflow

1. A workflow is monitored for delays, failures, and SLA violations.
2. The Analyzer evaluates incoming metrics and flags anomalies.
3. The Decision agent assesses the issue and determines a possible recovery action.
4. Low-risk actions can be executed automatically, while high-risk actions are sent for approval.
5. The Executor performs the approved action.
6. The Audit agent records the decision and outcome.

## Features

- Real-time workflow monitoring through WebSockets.
- ML-based anomaly detection using a PyTorch LSTM autoencoder.
- LLM-assisted reasoning using Google Gemini.
- Automated task reassignment and escalation.
- Human approval mechanism for high-risk actions.
- Decision logging with confidence scores.
- React dashboard for monitoring workflow status and agent activity.

## Demo

The demo uses an invoice-processing workflow.

- **Failure injection:** Simulate an approval delay.
- **Detection:** The system identifies a potential SLA breach.
- **Analysis:** The agents evaluate the failure and recommend a recovery action.
- **Approval:** A human reviews and approves the proposed action if required.
- **Recovery:** The workflow is reassigned or escalated.
- **Audit:** The action and its outcome are recorded.

## Tech Stack

**Frontend:** React, Vite, Tailwind CSS, Framer Motion, Recharts

**Backend:** FastAPI, Python, asyncio, WebSockets

**ML:** PyTorch, LSTM Autoencoder

**LLM:** Google Gemini

**Deployment:** Docker

## Running Locally

### Prerequisites
- Node.js 18+
- Python (backend requirements)

### Setup

```bash
npm install
```

Configure the Gemini API key if you want to enable LLM-based reasoning:

```env
VITE_GEMINI_API_KEY=your_key
```

Start the development server:

```bash
npm run dev
```

## Evaluation Metrics

The demo tracks the following workflow metrics:

| Metric | Baseline | With AutoFlow AI |
|---|---:|---:|
| Average workflow delay | 10 min | 4 min |
| Failure recovery time | 15 min | 3 min |
| Autonomous completion | 20% | 85% |

These values represent the demo's reported results.

## Project Objective

The project explores how multi-agent systems can be used to monitor workflows, detect operational issues, and carry out recovery actions while maintaining human oversight and traceability.
