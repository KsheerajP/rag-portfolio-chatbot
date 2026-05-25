import { useEffect, useRef } from "react";

interface Props {
  value: string;
  onChange: (v: string) => void;
  onSubmit: () => void;
  disabled?: boolean;
  placeholder?: string;
}

const MAX_LENGTH = 500;

export function ChatInput({ value, onChange, onSubmit, disabled, placeholder }: Props) {
  const taRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize the textarea to fit content (1 → max 6 lines).
  useEffect(() => {
    const el = taRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 160) + "px";
  }, [value]);

  function handleKey(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (value.trim() && !disabled) onSubmit();
    }
  }

  const canSend = value.trim().length > 0 && !disabled;
  const charsLeft = MAX_LENGTH - value.length;
  const nearLimit = charsLeft < 50;

  return (
    <div className="sticky bottom-0 z-10 bg-gradient-to-t from-neutral-950 via-neutral-950/95 to-transparent pt-4 pb-4 sm:pb-6">
      <div className="max-w-3xl mx-auto px-4 sm:px-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (canSend) onSubmit();
          }}
          className="group relative flex items-end gap-2 rounded-2xl border border-white/10 bg-neutral-900/80 backdrop-blur-xl shadow-card transition focus-within:border-brand-500/60 focus-within:shadow-glow"
        >
          <textarea
            ref={taRef}
            value={value}
            onChange={(e) => onChange(e.target.value.slice(0, MAX_LENGTH))}
            onKeyDown={handleKey}
            placeholder={placeholder ?? "Ask about a project, the tech stack, or anything else..."}
            disabled={disabled}
            rows={1}
            className="flex-1 resize-none bg-transparent px-4 py-3.5 text-[15px] text-neutral-100 placeholder:text-neutral-500 focus:outline-none disabled:opacity-60 max-h-[160px]"
          />
          <div className="flex items-center gap-2 pr-2 pb-2">
            {nearLimit && (
              <span className={`text-[11px] tabular-nums ${charsLeft < 0 ? "text-red-400" : "text-neutral-500"}`}>
                {charsLeft}
              </span>
            )}
            <button
              type="submit"
              disabled={!canSend}
              aria-label="Send message"
              className="grid place-items-center w-9 h-9 rounded-xl bg-gradient-brand text-white shadow-glow transition active:scale-95 disabled:opacity-40 disabled:cursor-not-allowed disabled:shadow-none enabled:hover:brightness-110"
            >
              {disabled ? (
                <svg viewBox="0 0 24 24" className="w-4 h-4 animate-spin">
                  <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="2.5" fill="none" opacity="0.25" />
                  <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="2.5" fill="none" strokeLinecap="round" />
                </svg>
              ) : (
                <svg viewBox="0 0 24 24" fill="none" className="w-4 h-4">
                  <path
                    d="M5 12h14m-6-7 7 7-7 7"
                    stroke="currentColor"
                    strokeWidth="2.4"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              )}
            </button>
          </div>
        </form>
        <div className="mt-2 text-center text-[11px] text-neutral-600">
          Powered by RAG · LangChain · ChromaDB · OpenAI
        </div>
      </div>
    </div>
  );
}
