import React from "react";
import { Cpu, Activity, Zap, AlertCircle } from "lucide-react";

const WorkflowStepDashboard = ({ step, metrics = [] }) => {
  const stepMetrics = metrics.filter(m => {
    const metricStep = typeof m.step === "string" ? m.step : "";
    const metricTransition = typeof m.transition === "string" ? m.transition : "";
    return metricStep === step || metricTransition.includes(step);
  });
  const avgDelay = stepMetrics.reduce((acc, m) => acc + (m.delay_ms || 0), 0) / (stepMetrics.length || 1);
  const avgFailureRate = stepMetrics.reduce((acc, m) => acc + (m.failure_rate || 0), 0) / (stepMetrics.length || 1);
  const avgLoad = stepMetrics.reduce((acc, m) => acc + (m.load_percent || 0), 0) / (stepMetrics.length || 1);

  return (
    <div className="bg-white rounded-2xl p-6 shadow-sm border border-black/5">
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 bg-slate-100 rounded-lg">
          <Cpu className="w-5 h-5 text-slate-600" />
        </div>
        <div>
          <h3 className="text-lg font-bold text-slate-900">Step: {step}</h3>
          <p className="text-[10px] text-slate-400 uppercase tracking-widest font-bold">Workflow Step Status</p>
        </div>
      </div>

      <div className="space-y-4">
        <MetricRow 
          icon={<Activity className="w-4 h-4 text-indigo-500" />} 
          label="Processing Delay" 
          value={`${avgDelay.toFixed(1)}min`} 
          status={avgDelay > 5 ? "warning" : "good"}
        />
        <MetricRow 
          icon={<AlertCircle className="w-4 h-4 text-rose-500" />} 
          label="Task Failure Rate" 
          value={`${avgFailureRate.toFixed(2)}%`} 
          status={avgFailureRate > 1 ? "critical" : "good"}
        />
        <MetricRow 
          icon={<Zap className="w-4 h-4 text-amber-500" />} 
          label="Resource Load" 
          value={`${avgLoad.toFixed(1)}%`} 
          status={avgLoad > 85 ? "warning" : "good"}
        />
      </div>

    </div>
  );
};

const MetricRow = ({ icon, label, value, status }) => (
  <div className="flex items-center justify-between p-3 bg-slate-50 rounded-xl border border-slate-100">
    <div className="flex items-center gap-3">
      {icon}
      <span className="text-xs font-medium text-slate-600">{label}</span>
    </div>
    <div className="flex items-center gap-3">
      <span className="text-sm font-bold text-slate-900">{value}</span>
      <div className={`w-2 h-2 rounded-full ${
        status === "good" ? "bg-emerald-500" : 
        status === "warning" ? "bg-amber-500" : "bg-rose-500"
      }`} />
    </div>
  </div>
);

export default WorkflowStepDashboard;
