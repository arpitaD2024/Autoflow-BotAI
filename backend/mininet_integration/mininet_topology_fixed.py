import random

class MockWorkflow:
    def __init__(self):
        self.steps = {}
        self.transitions = []
        self.is_running = False

    def addStep(self, name):
        self.steps[name] = {"type": "workflow_step", "status": "active", "sla_compliant": True}
        return name

    def addTransition(self, from_step, to_step):
        transition = {
            "id": f"{from_step}→{to_step}",
            "from": from_step,
            "to": to_step,
            "status": "active"
        }
        self.transitions.append(transition)
        return transition

    def start(self):
        self.is_running = True
        print("Workflow Engine Started")

    def stop(self):
        self.is_running = False
        print("Workflow Engine Stopped")

def build_workflow_topology():
    from config import WORKFLOW_STEPS
    
    workflow = MockWorkflow()
    
    # Invoice Processing Workflow Steps
    for step in WORKFLOW_STEPS:
        workflow.addStep(step)
    
    # Workflow Transitions
    transitions = [
        ('receive_invoice', 'validate_invoice'),
        ('validate_invoice', 'approve_invoice'),
        ('approve_invoice', 'process_payment')
    ]
    
    for from_step, to_step in transitions:
        workflow.addTransition(from_step, to_step)
    
    return workflow

# Global instance for the workflow simulation
workflow_instance = build_workflow_topology()
