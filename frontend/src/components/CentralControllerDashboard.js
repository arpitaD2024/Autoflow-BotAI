import React from "react";
import { Activity, Terminal } from "lucide-react";
import { BrainCircuit, ShieldAlert } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

const WorkflowOrchestratorDashboard = ({ logs }) => {
  return (
    <div className="bg-slate-900 rounded-2xl p-6 shadow-xl border border-white/10 h-[500px] overflow-hidden flex flex-col">
      <div className="flex items-center gap-2 mb-4 border-b border-white/10 pb-4">
        <BrainCircuit className="w-5 h-5 text-emerald-400" />
        <h3 className="text-sm font-medium text-emerald-400 uppercase tracking-wider">Workflow Orchestrator Decision Timeline</h3>
      </div>
      
      <div className="flex-1 overflow-y-auto space-y-4 pr-2 custom-scrollbar">
        {logs.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full gap-3 text-slate-500">
            <Activity className="w-8 h-8 animate-pulse text-emerald-600/40" />
            <p className="text-xs font-mono">Awaiting workflow data...</p>
          </div>
        )}
        <AnimatePresence initial={false}>
          {logs.map((log, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              className="border-l-2 border-emerald-500/30 pl-4 py-2"
            >
              <div className="flex items-center gap-2 mb-1">
                <span className="text-[10px] font-mono text-slate-500">
                  {log.timestamp}
                </span>
                <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${
                  log.risk_level === 'High' ? 'bg-rose-500/10 text-rose-400' : 'bg-emerald-500/10 text-emerald-400'
                }`}>
                  {log.status}
                </span>
              </div>
              
              <div className="flex items-start gap-3">
                <BrainCircuit className="w-4 h-4 text-indigo-400 mt-1 flex-shrink-0" />
                <p className="text-sm text-slate-300 italic">"{log.summary}"</p>
              </div>
              
              <div className="mt-3 flex items-center gap-3">
                <Activity className="w-4 h-4 text-amber-400 flex-shrink-0" />
                <p className="text-xs font-medium text-amber-400">Intervention: {log.intervention}</p>
              </div>
              
              {log.risk_level === 'High' && (
                <div className="mt-2 flex items-center gap-2 text-[10px] text-rose-400 font-bold uppercase tracking-widest">
                  <ShieldAlert className="w-3 h-3" /> SLA Breach Risk
                </div>
              )}
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
};

export default WorkflowOrchestratorDashboard;
