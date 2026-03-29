import random
import time
from config import PROCESSING_DELAY_SLA_MIN, TASK_FAILURE_SLA_PERCENT, RESOURCE_LOAD_SLA_PERCENT

class WorkflowStepAgent:
    def __init__(self, step_id):
        self.step_id = step_id
        self.history = []

    def analyze_telemetry(self, metrics):
        """Analyze telemetry for a specific workflow step."""
        anomalies = []
        for metric in metrics:
            if metric["delay_ms"] > PROCESSING_DELAY_SLA_MIN:
                anomalies.append({
                    "type": "processing_delay_exceeded",
                    "value": metric["delay_ms"],
                    "threshold": PROCESSING_DELAY_SLA_MIN,
                    "step": metric["step"],
                    "timestamp": time.time()
                })
            if metric["failure_rate"] > TASK_FAILURE_SLA_PERCENT:
                anomalies.append({
                    "type": "task_failure_exceeded",
                    "value": metric["failure_rate"],
                    "threshold": TASK_FAILURE_SLA_PERCENT,
                    "step": metric["step"],
                    "timestamp": time.time()
                })
            if metric["load_percent"] > RESOURCE_LOAD_SLA_PERCENT:
                anomalies.append({
                    "type": "resource_load_exceeded",
                    "value": metric["load_percent"],
                    "threshold": RESOURCE_LOAD_SLA_PERCENT,
                    "step": metric["step"],
                    "timestamp": time.time()
                })
        return anomalies

def get_workflow_step_agents(steps):
    """Factory to create agents for each workflow step."""
    return {step: WorkflowStepAgent(step) for step in steps}
