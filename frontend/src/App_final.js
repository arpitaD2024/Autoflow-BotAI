import React, { useEffect, useState, useCallback } from "react";
import { 
  Activity, Zap, AlertCircle, Cpu, Terminal, 
  BrainCircuit, MessageSquare, Send, X, Bot, User 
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
  const [isAgentOpen, setIsAgentOpen] = useState(false);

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
      
      if (safeData.anomalies?.length > 0) {
        performAIReasoning(safeData.anomalies);
      } else {
        setLogs(prev => [safeData.report || {}, ...prev].slice(0, 50));
      }
    });
    return () => ws.close();
  }, [performAIReasoning]);

  const avgDelay = metrics.reduce((acc, m) => acc + (m.delay_ms || 0), 0) / (metrics.length || 1);
  const avgFailureRate = metrics.reduce((acc, m) => acc + (m.failure_rate || 0), 0) / (metrics.length || 1);
  const avgLoad = metrics.reduce((acc, m) => acc + (m.load_percent || 0), 0) / (metrics.length || 1);

  return (
    <div className="h-screen w-screen bg-slate-100 p-4 overflow-hidden font-sans text-slate-900">
      {/* Main App Container */}
      <div className="max-w-[1600px] h-full mx-auto flex flex-col bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden">
        
        {/* HEADER */}
        <header className="h-16 flex-none border-b border-slate-100 px-8 flex items-center justify-between bg-white">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-indigo-600 rounded-lg flex items-center justify-center shadow-lg shadow-indigo-200">
              <BrainCircuit className="text-white w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold leading-none">AutoFlow AI</h1>
              <p className="text-[9px] text-slate-400 font-bold uppercase tracking-widest mt-1">ISP Orchestration</p>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <AnimatePresence>
              {isReasoning && (
                <motion.div 
                  initial={{ opacity: 0 }} 
                  animate={{ opacity: 1 }} 
                  exit={{ opacity: 0 }} 
                  className="flex items-center gap-2 px-3 py-1 bg-indigo-50 text-indigo-600 rounded-full border border-indigo-100 text-[10px] font-bold"
                >
                  <Terminal size={12} className="animate-pulse" /> AI REASONING
                </motion.div>
              )}
            </AnimatePresence>
            <button 
              onClick={() => setIsAgentOpen(!isAgentOpen)}
              className={`px-4 py-2 rounded-xl text-sm font-bold transition-all ${isAgentOpen ? 'bg-slate-100 text-slate-600' : 'bg-indigo-600 text-white shadow-lg shadow-indigo-100'}`}
            >
              {isAgentOpen ? "Hide Agent" : "Show Agent"}
            </button>
          </div>
        </header>

        {/* DASHBOARD BODY */}
        <div className="flex flex-1 overflow-hidden p-6 gap-6">
          
          {/* LEFT + MIDDLE: CHARTS + LOGS */}
          <div className="flex-1 flex gap-6 overflow-hidden">
            {/* MAIN CONTENT */}
            <main className="flex-1 overflow-y-auto pr-2">
              {/* STATS */}
              <div className="grid grid-cols-4 gap-4 mb-6">
                <StatCard icon={<Activity size={18}/>} label="Avg Delay" value={`${avgDelay.toFixed(1)}ms`} />
                <StatCard icon={<AlertCircle size={18}/>} label="Failure" value={`${avgFailureRate.toFixed(1)}%`} color="text-rose-600" />
                <StatCard icon={<Zap size={18}/>} label="Load" value={`${avgLoad.toFixed(1)}%`} />
                <StatCard icon={<Cpu size={18}/>} label="Nodes" value={topology.steps?.length || 0} />
              </div>

              {/* CHARTS + NODES */}
              <div className="grid grid-cols-12 gap-6">
                <div className="col-span-8 space-y-6">
                  <div className="grid grid-cols-2 gap-6">
                    <TelemetryVisualizer data={history} title="Network Load" dataKey="load_percent" color="#6366f1" />
                    <TelemetryVisualizer data={history} title="Latency Trend" dataKey="delay_ms" color="#f43f5e" />
                  </div>
                  <div className="grid grid-cols-2 gap-6">
                    {(topology.steps || []).slice(0, 2).map((step, index) => (
                      <WorkflowStepDashboard key={index} step={step} metrics={metrics} />
                    ))}
                  </div>
                </div>
                {/* MOVED LOGS TO MIDDLE - No longer full column */}
                <div className="col-span-4">
                  <WorkflowOrchestratorDashboard logs={logs} />
                </div>
              </div>
            </main>
            
            {/* APPROVAL QUEUE (slim column) */}
            <div className="w-64 flex-none">
              <ActionApprovalQueue 
                actions={pendingActions} 
                onApprove={(id) => setPendingActions(p => p.filter(a => a.id !== id))} 
              />
            </div>
          </div>

          {/* RIGHT SIDE: CHATBOT (owns right column) */}
          <AnimatePresence>
            {isAgentOpen && (
              <motion.aside 
                initial={{ width: 0, opacity: 0 }}
                animate={{ width: 380, opacity: 1 }}
                exit={{ width: 0, opacity: 0 }}
                className="flex-none border-l border-slate-100 bg-slate-50/50 rounded-r-2xl overflow-hidden shadow-xl"
              >
                <InlineChatbot onClose={() => setIsAgentOpen(false)} />
              </motion.aside>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
};

const InlineChatbot = ({ onClose }) => {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([{ role: "assistant", text: "AI Agent Online. How can I assist with network orchestration?", timestamp: new Date().toLocaleTimeString() }]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    const userMsg = { role: "user", text: input, timestamp: new Date().toLocaleTimeString() };
    setMessages(prev => [...prev, userMsg]);
    const currentInput = input;
    setInput("");

    try {
      const res = await fetch("http://localhost:8000/api/agent/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: currentInput }),
      });
      const data = await res.json();
      setMessages(prev => [...prev, { role: "assistant", text: data.answer, timestamp: new Date().toLocaleTimeString() }]);
    } catch {
      setMessages(prev => [...prev, { role: "assistant", text: "Backend not ready. Run 'cd backend && python app.py'", timestamp: new Date().toLocaleTimeString() }]);
    }
  };

  return (
    <div className="h-full flex flex-col">
      <div className="p-4 border-b flex justify-between items-center bg-slate-50">
        <div className="flex items-center gap-2">
          <Bot size={20} className="text-indigo-600" />
          <span className="font-bold text-slate-900">Live Agent</span>
        </div>
        <button onClick={onClose} className="text-slate-400 hover:text-slate-900 transition p-1 rounded-full hover:bg-slate-200">
          <X size={20} />
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-gradient-to-b from-slate-50 to-white">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[90%] p-3 rounded-2xl text-sm shadow-sm ${m.role === 'user' ? 'bg-indigo-600 text-white' : 'bg-white/80 border border-slate-200 backdrop-blur-sm'}`}>
              {m.text}
            </div>
          </div>
        ))}
      </div>
      <form onSubmit={handleSend} className="p-4 border-t bg-white/50 flex gap-2">
        <input 
          value={input} 
          onChange={(e) => setInput(e.target.value)} 
          placeholder="Ask about SLA status, workflows..." 
          className="flex-1 border border-slate-200 rounded-xl px-4 py-2 focus:ring-2 focus:ring-indigo-200 outline-none text-sm placeholder-slate-400"
        />
        <button type="submit" className="bg-indigo-600 text-white p-2 rounded-xl hover:bg-indigo-700 transition shadow-md">
          <Send size={18} />
        </button>
      </form>
    </div>
  );
};

const StatCard = ({ icon, label, value, color = "text-slate-900" }) => (
  <div className="bg-white p-4 rounded-xl shadow-sm border border-slate-200 flex items-center gap-3 hover:shadow-md transition-shadow">
    <div className="p-2 bg-slate-50 rounded-lg">{icon}</div>
    <div>
      <p className="text-xs uppercase font-bold text-slate-400 mb-1 tracking-wider">{label}</p>
      <p className={`text-xl font-bold ${color}`}>{value}</p>
    </div>
  </div>
);

export default App;

