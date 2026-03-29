import time
import random
from mininet_integration.mininet_metrics import get_workflow_metrics, get_workflow_topology
from agents.performance_agent import get_workflow_step_agents

class WorkflowOrchestrator:
    def __init__(self):
        self.topology = get_workflow_topology()
        self.agents = get_workflow_step_agents(self.topology["steps"])
        self.audit_trail = []
        self.approval_queue = []
        self.workflow_completion_rate = 95.0  # Mock metric
        self.human_intervention_rate = 5.0
        self.injected_anomalies = []

    def inject_anomaly(self, anomaly_type):
        print(f"Injected workflow anomaly requested: {anomaly_type}")
        self.injected_anomalies.append(anomaly_type)

    def apply_injected_anomalies(self, metrics):
        for anomaly_type in list(self.injected_anomalies):
            target_step = None
            if anomaly_type == "approval_delay":
                target_step = "approve_invoice"
            elif anomaly_type == "validation_failure":
                target_step = "validate_invoice"

            for m in metrics:
                if m["step"] == target_step:
                    if anomaly_type == "approval_delay":
                        m["delay_ms"] = round(m["delay_ms"] * 3.0, 2)
                        m["load_percent"] = round(m["load_percent"] + 20.0, 2)
                        m["failure_rate"] = round(m["failure_rate"] + 0.5, 2)
                    elif anomaly_type == "validation_failure":
                        m["failure_rate"] = round(m["failure_rate"] + 2.0, 2)
                        m["delay_ms"] = round(m["delay_ms"] * 1.5, 2)
                        m["load_percent"] = round(m["load_percent"] + 10.0, 2)
        self.injected_anomalies.clear()
        return metrics

    def run_cycle(self):
        """Run OODA cycle: Observe-Orient-Decide-Act for autonomous workflows."""
        metrics = get_workflow_metrics()
        metrics = self.apply_injected_anomalies(metrics)
        all_anomalies = []
        
        # Multi-Agent Collaboration:
        # 1. Observer Agent: Collect metrics
        # 2. Analyzer Agent: Detect anomalies (WorkflowStepAgents)
        for step, agent in self.agents.items():
            step_metrics = [m for m in metrics if step in m["step"]]
            anomalies = agent.analyze_telemetry(step_metrics)
            all_anomalies.extend(anomalies)
        
        # Orient: Generate audit trail
            
        # ML Predictor Integration (Mock for demo)
        ml_risks = random.randint(2, 8)
        report = {'ml_risk_score': ml_risks, 'risk_level': 'High', 'summary': f'ML Predictor detected {ml_risks} SLA risks in workflow metrics'}
        
        # Reason (Enhanced LLM Reasoning)
        report = self.generate_reasoning_report(all_anomalies)
        report['ml_risk_score'] = ml_risks
        
        # Decide & Act (Mocked)
        if all_anomalies:
            report = self.generate_reasoning_report(all_anomalies)
            if report.get("risk_level") == "High":
                approval_id = len(self.approval_queue)
                self.approval_queue.append({
                    "id": approval_id,
                    "step": report.get("steps_affected", [ "unknown"]),
                    "intervention": report.get("intervention"),
                    "risk": "High",
                    "pending": True
                })
                print(f"QUEUED for human approval ID:{approval_id} - {report.get('intervention')}")
            else:
                self.execute_intervention(all_anomalies)
        
        # Audit Agent: Final trail entry
        status = "success" if len(all_anomalies) == 0 else "interventions_executed"
        
        # Human Executive Summary per cycle
        if status == "success":
            summary = "System stable."
            intervention = "Monitoring continued."
        else:
            summary = "I just optimized a node."
            intervention = "Autonomous correction applied."
            
        final_audit = {
            "event": "Cycle complete",
            "status": status,
            "summary": summary,
            "intervention": intervention,
            "completion_rate": self.workflow_completion_rate,
            "intervention_rate": self.human_intervention_rate,
            "timestamp": time.strftime("%H:%M:%S")
        }
        self.audit_trail.append(final_audit)
        
        return {
            "metrics": metrics,
            "anomalies": all_anomalies,
            "report": final_audit,
            "topology": self.topology,
            "audit_trail": self.audit_trail[-5:],  # Last 5 entries
            "completion_rate": self.workflow_completion_rate,
            "intervention_rate": self.human_intervention_rate
        }

    def generate_reasoning_report(self, anomalies):
        """Decision Agent: LLM-style reasoning with audit trail."""
        audit_entry = {
            "event": "Workflow anomaly analysis",
            "anomaly_count": len(anomalies),
            "timestamp": time.strftime("%H:%M:%S"),
            "confidence": round(random.uniform(0.8, 0.99), 2)
        }
        
        if not anomalies:
            audit_entry["status"] = "Stable"
            audit_entry["risk_level"] = "Low"
            audit_entry["summary"] = "All workflows operating within SLA parameters."
            audit_entry["intervention"] = "Continue monitoring"
            audit_entry["reason"] = "No SLA breaches detected"
            self.audit_trail.append(audit_entry)
            return audit_entry
        
        steps_affected = list(set([a["step"] for a in anomalies]))
        types = list(set([a["type"] for a in anomalies]))
        
        summary = f"Detected {len(anomalies)} SLA violations across {len(steps_affected)} steps ({', '.join(steps_affected)}). Issues: {', '.join([t.replace('_exceeded', '') for t in types])}"
        
        risk = "Medium" if len(anomalies) < 3 else "High"
        if "task_failure" in str(types):
            intervention = "Reassign task to backup processor"
        elif "resource_load" in str(types):
            intervention = "Scale up resources / rebalance load"
        else:
            intervention = "Escalate for human review"
        
        audit_entry.update({
            "status": "SLA_Breach_Detected",
            "risk_level": risk,
            "summary": summary,
            "intervention": intervention,
            "reason": "Anomaly threshold exceeded",
            "steps_affected": steps_affected
        })
        
        self.audit_trail.append(audit_entry)
        return audit_entry

    def execute_intervention(self, anomalies):
        """Executor Agent: Self-corrects workflow issues."""
        # Simulate autonomous recovery
        for anomaly in anomalies:
            if "task_failure" in anomaly["type"]:
                print(f"Executor: Reassigned {anomaly['step']} task")
            elif "resource_load" in anomaly["type"]:
                print(f"Executor: Scaled resources for {anomaly['step']}")
        
        # Update metrics mock
        self.workflow_completion_rate = max(85.0, self.workflow_completion_rate - random.uniform(0, 2))
        self.human_intervention_rate = max(0, self.human_intervention_rate - 0.5)

# Global WorkflowOrchestrator instance
workflow_orchestrator = WorkflowOrchestrator()
