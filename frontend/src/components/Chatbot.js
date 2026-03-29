import React, { useState } from "react";
import { Send, X, Bot, User } from "lucide-react";
import { postChatMessage } from "../services/apiService";

const Chatbot = ({ onClose }) => {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Gemini AI Online. System status: Operational.",
      timestamp: new Date().toLocaleTimeString(),
    },
  ]);
  const [isSending, setIsSending] = useState(false);

  const appendMessage = (message) => {
    setMessages((prev) => [...prev, message].slice(-25));
  };

  const handleSend = async (event) => {
    event?.preventDefault();
    const trimmed = input.trim();
    if (!trimmed) return;

    appendMessage({
      role: "user",
      text: trimmed,
      timestamp: new Date().toLocaleTimeString(),
    });
    setInput("");
    setIsSending(true);

    try {
      const response = await postChatMessage(trimmed);
      appendMessage({
        role: "assistant",
        text: response.answer,
        timestamp: new Date().toLocaleTimeString(),
      });
    } catch (error) {
      appendMessage({
        role: "assistant",
        text: "Sorry, I'm having trouble connecting to the backend. Please ensure the backend server (cd backend && python app.py) is running on port 8000 and try again.",
        timestamp: new Date().toLocaleTimeString(),
      });
      console.error("Chatbot error:", error);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="h-full flex flex-col bg-white shadow-2xl z-50">
      <div className="flex items-center justify-between px-4 py-3 bg-blue-600 text-white">
        <div className="flex items-center gap-3">
          <Bot size={20} />
          <div>
            <div className="text-sm font-semibold">AutoFlow AI Agent</div>
            <div className="text-xs text-blue-100">Type a question and hit Send.</div>
          </div>
        </div>
        <button onClick={onClose} className="rounded-full p-2 bg-blue-700/90 hover:bg-blue-700 transition" aria-label="Close chat sidebar">
          <X size={18} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-slate-50">
        {messages.map((message, index) => (
          <div
            key={index}
            className={`rounded-2xl p-3 max-w-full ${message.role === "user" ? "bg-green-50 self-end text-slate-900" : "bg-white border border-slate-200 text-slate-900"}`}
          >
            <div className="flex items-center gap-2 mb-2 text-[11px] uppercase tracking-[0.18em] text-slate-500">
              {message.role === "user" ? <User className="w-3.5 h-3.5" /> : <Bot className="w-3.5 h-3.5" />}
              <span>{message.role === "user" ? "You" : "Agent"}</span>
              <span>•</span>
              <span>{message.timestamp}</span>
            </div>
            <div className="text-sm leading-6 whitespace-pre-wrap">{message.text}</div>
          </div>
        ))}
        {isSending && (
          <div className="rounded-2xl p-3 bg-slate-100 text-slate-700 text-sm">Sending...</div>
        )}
      </div>

      <form onSubmit={handleSend} className="border-t border-slate-200 p-4 bg-white">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Ask about SLA, workflow health, or audit status..."
            className="flex-1 rounded-2xl border border-slate-200 px-4 py-3 text-sm text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
          />
          <button
            type="submit"
            disabled={isSending}
            className="inline-flex items-center gap-2 rounded-2xl bg-blue-600 px-4 py-3 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            <Send size={16} />
            {isSending ? "Sending" : "Send"}
          </button>
        </div>
      </form>
    </div>
  );
};

export default Chatbot;
