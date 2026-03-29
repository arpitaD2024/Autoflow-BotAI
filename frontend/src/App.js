import React, { useEffect, useState, useCallback } from "react";
import { 
  Activity, Zap, AlertCircle, Cpu, Terminal, 
  BrainCircuit, MessageSquare, Send, X, Bot
} from "lucide-react";
import { GoogleGenAI } from "@google/genai";
import { connectWebSocket } from "./services/websocketService";
import { injectWorkflowAnomaly } from "./services/apiService";
import WorkflowOrchestratorDashboard from "./components/CentralControllerDashboard";
import TelemetryVisualizer from "./components/TelemetryVisualizer";
import ActionApprovalQueue from "./components/ActionApprovalQueue";
import WorkflowStepDashboard from "./components/NodeDashboard";
import { motion, AnimatePresence } from "framer-motion";

// Initialize Gemini
const getAI = () => {
  const apiKey = import.meta.env.VITE_GEMINI_API_KEY;
  if (!apiKey) return null;
  return new GoogleGenAI({ apiKey });
};
const ai = getAI();

const App = () => {
  const [metrics, setMetrics] = useState([]);
  const [history, setHistory] = useState([]);
  const [topology, setTopology] = useState({ steps: [], transitions: [] });
  const [logs, setLogs] = useState([]);
  const [pendingActions, setPendingActions] = useState([]);
  const [isReasoning, setIsReasoning] = useState(false);
  const [isAgentOpen, setIsAgentOpen] = useState(true);

  const performAIReasoning = useCallback(async (anomalies) => {
    if (!anomalies || anomalies.length === 0 || !ai) return;
    setIsReasoning(true);
    try {
      const model = ai.getGenerativeModel({ model: "gemini-1.5-flash" });
      const prompt = `Analyze network issues: ${JSON.stringify(anomalies)}. Return JSON with summary, intervention, risk_level.`;
      const result = await model.generateContent(prompt);
      const reasoning = JSON.parse(result.response.text().replace(/```json|```/g, ""));
      
      if (reasoning.risk_level === "High") {
        setPendingActions(prev => [{ id: Date.now(), title: reasoning.intervention, description: reasoning.summary, type: "critical" }, ...prev]);
      }
      setLogs(prev => [{ ...reasoning, status: "AI Reasoned", timestamp: new Date().toLocaleTimeString() }, ...prev].slice(0, 50));
    } catch (e) { 
      console.error("AI Error:", e); 
    } finally { 
      setIsReasoning(false); 
    }
  }, []);

  useEffect(() => {
    const ws = connectWebSocket((data) => {
      const safeData = data || {};
      const metricsData = safeData.metrics || [];
      setMetrics(metricsData);
      setHistory(prev => [...prev, ...metricsData.map(m => ({ ...m, timestamp: Date.now() }))].slice(-100));
      setTopology(safeData.topology || { steps: [], transitions: [] });
      
      // Always log the backend report so the timeline always has data
      if (safeData.report && safeData.report.summary) {
        setLogs(prev => [{ ...safeData.report, timestamp: new Date().toLocaleTimeString() }, ...prev].slice(0, 50));
      }
      if (safeData.anomalies?.length > 0) {
        performAIReasoning(safeData.anomalies);
      }
    });
    return () => ws.close();
  }, [performAIReasoning]);

  const avgDelay = metrics.reduce((acc, m) => acc + (m.delay_ms || 0), 0) / (metrics.length || 1);
  const avgFailureRate = metrics.reduce((acc, m) => acc + (m.failure_rate || 0), 0) / (metrics.length || 1);
  const avgLoad = metrics.reduce((acc, m) => acc + (m.load_percent || 0), 0) / (metrics.length || 1);

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-slate-50 font-sans text-slate-900">
      {/* HEADER */}
      <header className="h-16 flex-none bg-white border-b border-black/5 px-8 flex items-center justify-between z-40">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-indigo-600 rounded-xl flex items-center justify-center shadow-lg">
            <BrainCircuit className="text-white w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight leading-none">AutoFlow AI</h1>
            <p className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mt-1">ISP Orchestration</p>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <AnimatePresence>
            {isReasoning && (
              <motion.div 
                initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 20 }}
                className="flex items-center gap-2 px-3 py-1.5 bg-indigo-50 text-indigo-600 rounded-full border border-indigo-100"
              >
                <Terminal className="w-3 h-3 animate-pulse" />
                <span className="text-[10px] font-bold uppercase tracking-wider">AI Reasoning...</span>
              </motion.div>
            )}
          </AnimatePresence>
          <div className="flex items-center gap-2 px-3 py-1 bg-emerald-50 text-emerald-600 rounded-full border border-emerald-100 text-xs font-medium">
            <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse" /> System Online
          </div>
          <button
            onClick={() => setIsAgentOpen(!isAgentOpen)}
            className="bg-indigo-600 text-white px-4 py-2 rounded-full flex items-center gap-2 hover:bg-indigo-700 transition text-sm font-semibold shadow-md"
          >
            <MessageSquare size={16} /> {isAgentOpen ? "Close" : "Open"} Agent
          </button>
        </div>
      </header>

      {/* MAIN BODY — flex row: content + docked sidebar */}
      <div className="flex flex-1 overflow-hidden p-6 gap-6">
        <main className="flex-1 overflow-y-auto">
          <div className="max-w-[1600px] mx-auto space-y-6">
            {/* STAT CARDS */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
              <StatCard icon={<Activity />} label="Avg Delay" value={`${avgDelay.toFixed(1)}m`} />
              <StatCard icon={<AlertCircle />} label="Failure Rate" value={`${avgFailureRate.toFixed(1)}%`} color="text-rose-600" />
              <StatCard icon={<Zap />} label="Resource Load" value={`${avgLoad.toFixed(1)}%`} />
              <StatCard icon={<Cpu />} label="Active Steps" value={topology.steps?.length || 0} />
            </div>

            {/* MAIN GRID — 12 columns: 8 for charts/nodes, 4 for logs */}
            <div className="grid grid-cols-12 gap-6">
              {/* LEFT — charts and workflow nodes */}
              <div className="col-span-12 lg:col-span-8 space-y-6">
                {/* Workflow Controls */}
                <div className="bg-white p-6 rounded-2xl border border-black/5 shadow-sm">
                  <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-4">Workflow Controls</h3>
                  <div className="flex gap-4">
                    <button
                      onClick={() => injectWorkflowAnomaly("delay")}
                      className="flex-1 bg-amber-50 text-amber-700 p-3 rounded-xl border border-amber-200 hover:bg-amber-100 font-medium transition"
                    >
                      Inject Delay
                    </button>
                    <button
                      onClick={() => injectWorkflowAnomaly("failure")}
                      className="flex-1 bg-rose-50 text-rose-700 p-3 rounded-xl border border-rose-200 hover:bg-rose-100 font-medium transition"
                    >
                      Inject Failure
                    </button>
                  </div>
                </div>

                {/* Telemetry Charts */}
                <div className="grid grid-cols-2 gap-6">
                  <TelemetryVisualizer data={history} title="System Load (%)" dataKey="load_percent" color="#6366f1" />
                  <TelemetryVisualizer data={history} title="Latency (ms)" dataKey="delay_ms" color="#f43f5e" />
                </div>

                {/* Workflow Step Nodes — the "two boxes" */}
                <div className="grid grid-cols-2 gap-6">
                  {(topology.steps || []).slice(0, 2).map((step, index) => (
                    <WorkflowStepDashboard key={index} step={step} metrics={metrics} />
                  ))}
                </div>
              </div>

              {/* RIGHT — logs and approval queue */}
              <div className="col-span-12 lg:col-span-4 space-y-6">
                <ActionApprovalQueue
                  actions={pendingActions}
                  onApprove={(id) => setPendingActions(p => p.filter(a => a.id !== id))}
                />
                <WorkflowOrchestratorDashboard logs={logs} />
              </div>
            </div>
          </div>
        </main>

        {/* DOCKED CHATBOT SIDEBAR — flex item, pushes main content left */}
        {isAgentOpen && (
          <aside className="w-[320px] flex-none">
            <InlineChatbot onClose={() => setIsAgentOpen(false)} />
          </aside>
        )}
      </div>
    </div>
  );
};

const InlineChatbot = ({ onClose }) => {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([
    { role: "assistant", text: "AI Agent Online. How can I assist with network orchestration?", timestamp: new Date().toLocaleTimeString() }
  ]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    const userMsg = { role: "user", text: input, timestamp: new Date().toLocaleTimeString() };
    setMessages(prev => [...prev, userMsg]);
    const currentInput = input;
    setInput("");

    try {
      const res = await fetch("/api/agent/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: currentInput }),
      });
      const data = await res.json();
      setMessages(prev => [...prev, { role: "assistant", text: data.answer, timestamp: new Date().toLocaleTimeString() }]);
    } catch {
      setMessages(prev => [...prev, { role: "assistant", text: "Error: Backend not responding. Check python app.py status.", timestamp: new Date().toLocaleTimeString() }]);
    }
  };

  return (
    <div className="h-full flex flex-col bg-white rounded-2xl border border-black/5 shadow-sm overflow-hidden">
      <div className="p-4 border-b flex justify-between items-center bg-slate-50">
        <div className="flex items-center gap-2">
          <Bot size={20} className="text-indigo-600" />
          <span className="font-bold text-sm">Network AI Agent</span>
        </div>
        <button onClick={onClose} className="text-slate-400 hover:text-black transition p-1 rounded-full hover:bg-slate-200">
          <X size={20} />
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-slate-50/50">
        {messages.map((m, i) => (
          <div key={i} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
            <div className={`max-w-[85%] p-3 rounded-2xl text-sm ${m.role === "user" ? "bg-indigo-600 text-white" : "bg-white border shadow-sm text-slate-800"}`}>
              {m.text}
            </div>
            <span className="text-[9px] text-slate-400 mt-1 px-1">{m.timestamp}</span>
          </div>
        ))}
      </div>
      <form onSubmit={handleSend} className="p-4 border-t bg-white flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type a message..."
          className="flex-1 border rounded-xl px-4 py-2 focus:ring-2 focus:ring-indigo-100 outline-none text-sm"
        />
        <button type="submit" className="bg-indigo-600 text-white p-2 rounded-xl hover:bg-indigo-700 transition shadow-lg shadow-indigo-100">
          <Send size={18} />
        </button>
      </form>
    </div>
  );
};

const StatCard = ({ icon, label, value, color = "text-slate-900" }) => (
  <div className="bg-white p-6 rounded-2xl shadow-sm border border-black/5 flex items-center gap-4">
    <div className="p-3 bg-slate-50 rounded-xl text-indigo-600">{icon}</div>
    <div>
      <p className="text-[10px] uppercase font-bold text-slate-400 mb-1 tracking-wider">{label}</p>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
    </div>
  </div>
);

export default App;
