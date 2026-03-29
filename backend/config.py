import os
from dotenv import load_dotenv

load_dotenv()

# Workflow SLA Thresholds (Service Level Agreements)
PROCESSING_DELAY_SLA_MIN = 5.0
TASK_FAILURE_SLA_PERCENT = 1.0
RESOURCE_LOAD_SLA_PERCENT = 85.0

# Server Configuration
PORT = 8000
HOST = "0.0.0.0"

# Simulation Settings
SIMULATION_INTERVAL_SEC = 2.0
WORKFLOW_STEP_COUNT = 4
TASK_FAILURE_PROBABILITY = 0.05

# Invoice Processing Workflow Steps
WORKFLOW_STEPS = [
    'receive_invoice',
    'validate_invoice', 
    'approve_invoice',
    'process_payment'
]
