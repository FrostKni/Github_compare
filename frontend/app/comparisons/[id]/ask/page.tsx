"use client";
import { useState, useRef, useEffect } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import { Send, Loader2, ArrowLeft, ExternalLink } from "lucide-react";
import type { AskResponse } from "@/types";

interface Message {
  role: "user" | "assistant";
  content: string;
  citations?: AskResponse["citations"];
  confidence?: number;
}

const SUGGESTIONS = [
  "Which repo handles errors more consistently?",
  "Which repo has better test coverage?",
  "What are the main architectural differences?",
  "Which repo is easier to extend?",
];

export default function AskPage() {
  const { id } = useParams<{ id: string }>();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async (question: string) => {
    if (!question.trim() || loading) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", content: question }]);
    setLoading(true);
    try {
      const res = await api.ask(id, question);
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content: res.answer,
          citations: res.citations,
          confidence: res.confidence,
        },
      ]);
    } catch (err: any) {
      setMessages((m) => [
        ...m,
        { role: "assistant", content: `Error: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto px-6 py-8 flex flex-col h-[calc(100vh-64px)]">
      <div className="flex items-center gap-3 mb-6">
        <Link href={`/comparisons/${id}/report`}
          className="text-muted-foreground hover:text-foreground transition-colors">
          <ArrowLeft size={16} />
        </Link>
        <h1 className="font-semibold">Ask about these repos</h1>
        <span className="text-xs text-muted-foreground font-mono bg-muted px-2 py-0.5 rounded">
          {id.slice(0, 8)}…
        </span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 pb-4">
        {messages.length === 0 && (
          <div className="space-y-3">
            <p className="text-sm text-muted-foreground">Try asking:</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => send(s)}
                  className="text-left text-sm border border-border rounded-lg p-3 hover:bg-accent transition-colors"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[85%] space-y-2 ${msg.role === "user" ? "items-end" : "items-start"} flex flex-col`}>
              <div className={`rounded-lg px-4 py-3 text-sm ${
                msg.role === "user"
                  ? "bg-indigo-600 text-white"
                  : "bg-card border border-border"
              }`}>
                {msg.content}
              </div>

              {msg.citations && msg.citations.length > 0 && (
                <div className="space-y-1 w-full">
                  <p className="text-xs text-muted-foreground">
                    Citations · confidence {Math.round((msg.confidence ?? 0) * 100)}%
                  </p>
                  {msg.citations.map((c, ci) => (
                    <div key={ci} className="text-xs bg-muted/50 border border-border rounded px-2 py-1 flex items-center gap-2">
                      <span className="text-indigo-400 font-medium">{c.repo}</span>
                      <code className="text-muted-foreground truncate flex-1">{c.file}</code>
                      <span className="text-muted-foreground shrink-0">:{c.lines}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-card border border-border rounded-lg px-4 py-3">
              <Loader2 size={14} className="animate-spin text-muted-foreground" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => { e.preventDefault(); send(input); }}
        className="flex gap-2 pt-4 border-t border-border"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask anything about these repositories…"
          className="flex-1 bg-card border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-1 focus:ring-indigo-500"
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg transition-colors"
        >
          <Send size={14} />
        </button>
      </form>
    </div>
  );
}
