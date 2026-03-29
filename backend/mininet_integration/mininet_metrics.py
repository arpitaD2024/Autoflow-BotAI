import random
import time
from config import WORKFLOW_STEPS
from mininet_integration.mininet_topology_fixed import workflow_instance

def get_workflow_metrics():
    """Simulates pulling metrics from workflow steps (Observer Agent)."""
    metrics = []
    for step in WORKFLOW_STEPS:
        # Simulate dynamic workflow conditions
        delay_ms = random.uniform(1.0, 4.0)
        failure_rate = random.uniform(0.0, 0.5)
        load_percent = random.uniform(20.0, 70.0)
        
        # Add SLA breaches randomly
        if random.random() < 0.1:
            delay_ms *= 3.0
            failure_rate += 1.5
            load_percent += 25.0
        
        metrics.append({
            "step": step,
            "delay_ms": round(delay_ms, 2),
            "failure_rate": round(failure_rate, 2),
            "load_percent": round(load_percent, 2),
            "timestamp": time.time()
        })
    return metrics

def get_workflow_topology():
    """Returns the current workflow topology."""
    return {
        "steps": list(workflow_instance.steps.keys()),
        "transitions": [
            {"id": t["id"], "from": t["from"], "to": t["to"], "status": t["status"]}
            for t in workflow_instance.transitions
        ]
    }
