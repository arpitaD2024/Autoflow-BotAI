const API_BASE_URL = "http://localhost:8000";

export const fetchAuditTrail = async () => {
  const response = await fetch(`${API_BASE_URL}/api/audit_trail`);
  if (!response.ok) throw new Error("Failed to fetch audit trail");
  return response.json();
};

export const injectWorkflowAnomaly = async (type) => {
  const response = await fetch(`${API_BASE_URL}/api/inject_workflow_anomaly`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ type }),
  });
  if (!response.ok) throw new Error("Failed to inject anomaly");
  return response.json();
};

export const postChatMessage = async (question) => {
  const response = await fetch(`${API_BASE_URL}/api/agent/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!response.ok) throw new Error("Failed to send chat message");
  return response.json();
};
