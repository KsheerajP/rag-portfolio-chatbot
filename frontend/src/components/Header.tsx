interface Props {
  online?: boolean;
  onReset?: () => void;
  canReset?: boolean;
}

export function Header({ online = true, onReset, canReset }: Props) {
  return (
    <header className="sticky top-0 z-20 border-b border-white/5 bg-neutral-950/80 backdrop-blur-xl">
      <div className="max-w-3xl mx-auto px-4 sm:px-6 py-3 flex items-center gap-3">
        <div className="relative">
          <div className="w-9 h-9 rounded-xl bg-gradient-brand grid place-items-center shadow-glow">
            <svg viewBox="0 0 24 24" fill="none" className="w-5 h-5 text-white">
              <path
                d="M12 2L2 7v7l10 5 10-5V7L12 2z"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <path
                d="M2 7l10 5 10-5M12 12v10"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
          {online && (
            <span className="absolute -bottom-0.5 -right-0.5 w-3 h-3 rounded-full bg-emerald-500 ring-2 ring-neutral-950">
              <span className="absolute inset-0 rounded-full bg-emerald-500 animate-ping opacity-60" />
            </span>
          )}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h1 className="text-[15px] font-semibold tracking-tight truncate">
              Ksheeraj's Portfolio Bot
            </h1>
            <span className="hidden sm:inline-flex items-center gap-1 text-[11px] text-emerald-400 font-medium">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              online
            </span>
          </div>
          <p className="text-xs text-neutral-500 truncate">
            Ask anything about my AI/ML projects
          </p>
        </div>
        {canReset && (
          <button
            onClick={onReset}
            title="New chat"
            className="text-xs text-neutral-400 hover:text-white px-3 py-1.5 rounded-lg border border-white/10 hover:border-white/20 hover:bg-white/5 transition flex items-center gap-1.5"
          >
            <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
              <path
                d="M12 5v14M5 12h14"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
              />
            </svg>
            New
          </button>
        )}
      </div>
    </header>
  );
}
