import { useEffect, useRef, useState } from "react";
import { sendChat } from "../api/chat";
import { ChatInput } from "./ChatInput";
import { EmptyState } from "./EmptyState";
import { Header } from "./Header";
import { MessageBubble, type Message } from "./MessageBubble";

export function ChatWindow() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const [showScrollDown, setShowScrollDown] = useState(false);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  // Track if user has scrolled away from bottom — show "jump to latest" button.
  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    function onScroll() {
      if (!el) return;
      const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
      setShowScrollDown(distanceFromBottom > 200);
    }
    el.addEventListener("scroll", onScroll, { passive: true });
    return () => el.removeEventListener("scroll", onScroll);
  }, []);

  async function submit(text: string) {
    const question = text.trim();
    if (!question || loading) return;
    setError(null);
    const userMsg: Message = { role: "user", content: question };
    const history = messages
      .filter((m) => m.role === "user" || m.role === "assistant")
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content }));
    setMessages((prev) => [...prev, userMsg, { role: "assistant", content: "" }]);
    setInput("");
    setLoading(true);
    try {
      const res = await sendChat(question, history);
      setMessages((prev) => {
        const next = prev.slice(0, -1);
        next.push({
          role: "assistant",
          content: res.answer,
          sources: res.sources,
          metrics: res.eval_metrics,
          followups: res.suggested_followups ?? [],
        });
        return next;
      });
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Unknown error");
      setMessages((prev) => prev.slice(0, -1));
    } finally {
      setLoading(false);
    }
  }

  function resetConversation() {
    setMessages([]);
    setInput("");
    setError(null);
  }

  function jumpToBottom() {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }

  return (
    <div className="app-bg min-h-screen min-h-[100dvh] flex flex-col">
      <Header
        online={!error}
        onReset={resetConversation}
        canReset={messages.length > 0}
      />

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto overscroll-contain"
      >
        <div className="max-w-3xl mx-auto px-4 sm:px-6 py-6">
          {messages.length === 0 ? (
            <EmptyState onPick={(q) => submit(q)} />
          ) : (
            <>
              {messages.map((m, i) => {
                const isLast = i === messages.length - 1;
                return (
                  <MessageBubble
                    key={i}
                    msg={m}
                    onPickFollowup={isLast ? (q) => submit(q) : undefined}
                    disabled={loading}
                  />
                );
              })}
            </>
          )}

          {error && (
            <div className="mb-4 mx-auto max-w-md text-sm text-red-300 bg-red-950/40 border border-red-900/60 rounded-xl px-4 py-3 flex items-start gap-2 animate-fade-in">
              <svg viewBox="0 0 24 24" fill="none" className="w-4 h-4 mt-0.5 shrink-0 text-red-400">
                <path
                  d="M12 9v4m0 4h.01M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <div className="flex-1 min-w-0">
                <div className="font-medium">Something went wrong</div>
                <div className="text-xs text-red-400/80 mt-0.5 break-words">{error}</div>
              </div>
            </div>
          )}

          <div ref={endRef} />
        </div>
      </div>

      {showScrollDown && (
        <button
          onClick={jumpToBottom}
          aria-label="Jump to latest"
          className="fixed bottom-28 right-6 z-10 w-10 h-10 rounded-full bg-neutral-900/90 border border-white/10 grid place-items-center shadow-card backdrop-blur-md hover:bg-neutral-800 transition animate-fade-in"
        >
          <svg viewBox="0 0 24 24" fill="none" className="w-4 h-4 text-neutral-300">
            <path
              d="M12 5v14m-7-7 7 7 7-7"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      )}

      <ChatInput
        value={input}
        onChange={setInput}
        onSubmit={() => submit(input)}
        disabled={loading}
      />
    </div>
  );
}
