"use client";

import { useEffect, useRef, useState } from "react";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { Button } from "@/components/ui/Button";
import { inputClasses } from "@/components/ui/FormField";
import {
  AIApiError,
  AIMessageResponse,
  createConversation,
  getAIStatus,
  sendAIMessage,
} from "@/lib/ai-api";
import { getAccessToken } from "@/lib/auth-client";
import { Sparkles } from "lucide-react";

interface DisplayMessage {
  role: "user" | "assistant";
  content: string;
  citations?: AIMessageResponse["citations"];
}

export default function AIAssistantPage() {
  const [configured, setConfigured] = useState<boolean | null>(null);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getAIStatus().then((s) => setConfigured(s.configured));
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim()) return;
    setError(null);

    const userText = input;
    setMessages((prev) => [...prev, { role: "user", content: userText }]);
    setInput("");
    setSending(true);

    try {
      let convId = conversationId;
      if (!convId) {
        const conv = await createConversation("en", getAccessToken());
        convId = conv.id;
        setConversationId(convId);
      }
      const reply = await sendAIMessage(convId, userText, getAccessToken());
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: reply.content, citations: reply.citations },
      ]);
    } catch (err) {
      if (err instanceof AIApiError && err.status === 503) {
        setError(err.message);
      } else {
        setError("Something went wrong. Please try again.");
      }
    } finally {
      setSending(false);
    }
  }

  return (
    <>
      <SiteHeader />
      <main className="mx-auto flex min-h-[70vh] max-w-3xl flex-col px-5 py-14 sm:px-8">
        <div className="flex items-center gap-3">
          <Sparkles className="text-saffron-400" size={24} />
          <h1 className="font-display text-2xl font-bold text-ivory-100 sm:text-3xl">Dharma AI</h1>
        </div>
        <p className="mt-2 max-w-xl text-sm text-ivory-300">
          Ask about heritage, temple history, or publicly documented law. Dharma AI cites its
          sources and says plainly when it doesn't have one — it is not a lawyer and does not give
          legal advice.
        </p>

        {configured === false && (
          <div className="mt-8 rounded-sm border border-saffron-500/30 bg-navy-800/60 px-6 py-5">
            <p className="font-medium text-ivory-100">The AI assistant isn't configured yet</p>
            <p className="mt-2 text-sm text-ivory-300">
              This deployment hasn't set an AI provider API key. All other features of Sanatan
              Raksha — temples, legal resources, reporting, community directory — work normally
              without it. An administrator can enable Dharma AI by setting{" "}
              <code className="rounded-sm bg-navy-700 px-1.5 py-0.5 text-xs">GEMINI_API_KEY</code>{" "}
              in the backend's environment. See{" "}
              <code className="rounded-sm bg-navy-700 px-1.5 py-0.5 text-xs">AI_RAG_GUIDE.md</code>{" "}
              for setup instructions.
            </p>
          </div>
        )}

        {configured && (
          <>
            <div
              ref={scrollRef}
              className="mt-8 flex-1 space-y-4 overflow-y-auto rounded-sm border border-brass-400/20 bg-navy-800/40 p-5"
              style={{ minHeight: "320px", maxHeight: "50vh" }}
            >
              {messages.length === 0 && (
                <p className="text-sm text-ivory-300/60">
                  Ask a question to get started — e.g. "What does the Places of Worship Act say?"
                </p>
              )}
              {messages.map((m, i) => (
                <div key={i} className={m.role === "user" ? "text-right" : "text-left"}>
                  <div
                    className={
                      m.role === "user"
                        ? "inline-block rounded-sm bg-saffron-600/20 px-4 py-2.5 text-sm text-ivory-100"
                        : "inline-block rounded-sm bg-navy-700 px-4 py-2.5 text-sm text-ivory-200"
                    }
                  >
                    <p className="whitespace-pre-wrap">{m.content}</p>
                    {m.citations && m.citations.length > 0 && (
                      <ul className="mt-2 space-y-1 border-t border-brass-400/20 pt-2 text-xs text-brass-400">
                        {m.citations.map((c) => (
                          <li key={c.chunk_id}>
                            {c.url ? (
                              <a href={c.url} target="_blank" rel="noopener noreferrer" className="underline">
                                {c.title}
                              </a>
                            ) : (
                              c.title
                            )}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              ))}
            </div>

            {error && (
              <p role="alert" className="mt-3 rounded-sm border border-red-800/50 bg-red-950/30 px-3.5 py-2.5 text-sm text-red-300">
                {error}
              </p>
            )}

            <form onSubmit={handleSend} className="mt-4 flex gap-3">
              <input
                className={inputClasses}
                placeholder="Ask Dharma AI…"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={sending}
              />
              <Button type="submit" disabled={sending || !input.trim()}>
                {sending ? "Sending…" : "Send"}
              </Button>
            </form>
          </>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
