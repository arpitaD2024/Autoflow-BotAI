import React, { useState } from "react";
import { Send, Bot, User } from "lucide-react";
import { postChatMessage } from "../services/apiService";

const ChatbotInterface = () => {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hi there! Ask me about SLA status, workflow health, or recent audit trail events.",
      timestamp: new Date().toLocaleTimeString(),
    },
  ]);
  const [isSending, setIsSending] = useState(false);

  const appendMessage = (message) => {
    setMessages((prev) => [...prev, message].slice(-12));
  };

  const sendMessage = async () => {
    const trimmed = input.trim();
    if (!trimmed) return;

    const userMessage = {
      role: "user",
      text: trimmed,
      timestamp: new Date().toLocaleTimeString(),
    };
    appendMessage(userMessage);
    setInput("");
    setIsSending(true);

    try {
      const response = await postChatMessage(trimmed);
      appendMessage({
        role: "assistant",
        text: response.answer || "I couldn’t retrieve a response right now.",
        timestamp: new Date().toLocaleTimeString(),
      });
    } catch (error) {
      appendMessage({
        role: "assistant",
        text: "I encountered an error while getting the answer. Please try again.",
        timestamp: new Date().toLocaleTimeString(),
      });
      console.error("Chatbot error:", error);
    } finally {
      setIsSending(false);
    }
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="bg-white/85 rounded-2xl p-5 shadow-2xl border border-white/70 flex flex-col h-full backdrop-blur-xl">
      <div className="flex items-center gap-3 mb-4">
        <div className="p-3 rounded-2xl bg-sky-50 text-sky-600">
          <Bot className="w-5 h-5" />
        </div>
        <div>
          <h3 className="text-sm font-semibold text-slate-900">Orchestrator Chat</h3>
          <p className="text-xs text-slate-500">Ask about SLA status, recent audit trail, or workflow health.</p>
        </div>
      </div>

      <div className="space-y-3 mb-4 overflow-y-auto max-h-[320px] px-1">
        {messages.map((message, index) => (
          <div
            key={`${message.role}-${index}`}
            className={`rounded-2xl p-3 ${message.role === "user" ? "bg-slate-100 self-end text-slate-900" : "bg-slate-50 text-slate-800"}`}
          >
            <div className="flex items-center gap-2 mb-2 text-[11px] uppercase tracking-[0.18em] text-slate-500">
              {message.role === "user" ? <User className="w-3.5 h-3.5" /> : <Bot className="w-3.5 h-3.5" />}
              <span>{message.role === "user" ? "You" : "Agent"}</span>
              <span>•</span>
              <span>{message.timestamp}</span>
            </div>
            <p className="text-sm leading-6 whitespace-pre-wrap">{message.text}</p>
          </div>
        ))}
      </div>

      <div className="mt-auto">
        <label className="sr-only" htmlFor="chat-input">Send message</label>
        <textarea
          id="chat-input"
          rows={3}
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isSending}
          placeholder="Ask the orchestrator something like: What's the current SLA status?"
          className="w-full rounded-2xl border border-slate-200 bg-slate-50/90 px-4 py-3 text-sm text-slate-900 focus:border-sky-400 focus:outline-none focus:ring-2 focus:ring-sky-100 resize-none"
        />
        <div className="mt-3 flex items-center justify-between gap-3">
          <p className="text-[11px] text-slate-400">Enter to send, Shift+Enter for a new line.</p>
          <button
            type="button"
            onClick={sendMessage}
            disabled={isSending}
            className="inline-flex items-center gap-2 rounded-2xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            <Send className="w-4 h-4" />
            {isSending ? "Thinking..." : "Send"}
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatbotInterface;
