interface Props {
  suggestions: string[];
  onPick: (q: string) => void;
  disabled?: boolean;
}

export function FollowupChips({ suggestions, onPick, disabled }: Props) {
  if (!suggestions.length) return null;
  return (
    <div className="animate-fade-in">
      <div className="text-[10px] uppercase tracking-wider text-neutral-500 font-semibold mb-1.5 px-1 flex items-center gap-1.5">
        <svg viewBox="0 0 24 24" fill="none" className="w-3 h-3">
          <path
            d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.74V17a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1v-2.26A7 7 0 0 0 12 2z"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        Try next
      </div>
      <div className="flex flex-wrap gap-1.5">
        {suggestions.map((s) => (
          <button
            key={s}
            onClick={() => onPick(s)}
            disabled={disabled}
            className="group inline-flex items-center gap-1.5 text-[12px] text-neutral-300 px-3 py-1.5 rounded-full border border-white/10 bg-white/[0.02] hover:bg-white/[0.06] hover:border-brand-500/40 hover:text-white transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <span className="text-left">{s}</span>
            <svg
              viewBox="0 0 24 24"
              fill="none"
              className="w-3 h-3 text-neutral-500 group-hover:text-brand-400 group-hover:translate-x-0.5 transition shrink-0"
            >
              <path
                d="M5 12h14m-6-7 7 7-7 7"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </button>
        ))}
      </div>
    </div>
  );
}
