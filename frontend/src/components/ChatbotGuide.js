import React from "react";
import { MessageCircle, Sparkles, ShieldCheck, Wand2 } from "lucide-react";

const ChatbotGuide = () => (
  <div className="bg-white rounded-2xl p-6 shadow-sm border border-black/5 space-y-4">
    <div className="flex items-center gap-3">
      <div className="p-3 bg-indigo-50 rounded-2xl">
        <MessageCircle className="w-5 h-5 text-indigo-600" />
      </div>
      <div>
        <h3 className="text-sm font-semibold text-slate-900">Agent Chat Guide</h3>
        <p className="text-xs text-slate-500">Use this as a customer-facing workflow assistant.</p>
      </div>
    </div>

    <div className="space-y-3 text-sm text-slate-600">
      <p>Talk to AutoFlow AI like a workflow owner. These prompts help the agent understand your intent and act on your business needs.</p>
      <div className="rounded-2xl bg-slate-50 p-4 text-slate-700 border border-slate-100">
        <p className="text-xs uppercase tracking-[0.2em] text-slate-400 font-semibold mb-2">Try these prompts</p>
        <ul className="space-y-2 text-sm">
          <li>• "Detect delays in invoice approval and suggest a recovery path."</li>
          <li>• "If validation fails, escalate to procurement and create a follow-up task."</li>
          <li>• "Monitor this workflow and auto-fix SLA breaches when possible."</li>
          <li>• "Explain the current status and recommended next action for the customer."</li>
        </ul>
      </div>
    </div>

    <div className="grid grid-cols-2 gap-3">
      <GuideCard icon={<Sparkles className="w-4 h-4 text-amber-500" />} title="Learn" text="Teach the agent what matters most for your process." />
      <GuideCard icon={<ShieldCheck className="w-4 h-4 text-emerald-500" />} title="Act" text="Let the agent catch issues and propose fixes." />
      <GuideCard icon={<Wand2 className="w-4 h-4 text-violet-500" />} title="Monitor" text="Track workflow health with real-time alerts." />
      <GuideCard icon={<MessageCircle className="w-4 h-4 text-sky-500" />} title="Review" text="See the audit trail to verify every decision." />
    </div>
  </div>
);

const GuideCard = ({ icon, title, text }) => (
  <div className="rounded-2xl border border-slate-100 bg-slate-50 p-3">
    <div className="flex items-center gap-2 mb-2">
      {icon}
      <span className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">{title}</span>
    </div>
    <p className="text-sm text-slate-600">{text}</p>
  </div>
);

export default ChatbotGuide;
