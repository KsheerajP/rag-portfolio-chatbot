interface Props {
  onPick: (q: string) => void;
}

interface Suggestion {
  emoji: string;
  title: string;
  question: string;
  hint: string;
}

const SUGGESTIONS: Suggestion[] = [
  {
    emoji: "🧠",
    title: "MEDIC project",
    question: "What is MEDIC and what accuracy did it achieve?",
    hint: "Voice-to-PCR EMS assistant",
  },
  {
    emoji: "🎮",
    title: "RL projects",
    question: "Which projects use reinforcement learning?",
    hint: "Footsies + Scotland Yard",
  },
  {
    emoji: "🛠️",
    title: "Tech stack",
    question: "What is Ksheeraj's overall tech stack?",
    hint: "Languages, frameworks, tools",
  },
  {
    emoji: "📜",
    title: "All projects",
    question: "List all of his projects",
    hint: "11 AI/ML projects",
  },
];

export function EmptyState({ onPick }: Props) {
  return (
    <div className="animate-fade-in py-8 sm:py-12">
      <div className="text-center mb-8 sm:mb-10">
        <div className="mx-auto w-14 h-14 rounded-2xl bg-gradient-brand grid place-items-center shadow-glow mb-4">
          <svg viewBox="0 0 24 24" fill="none" className="w-7 h-7 text-white">
            <path
              d="M21 12c0 4.97-4.03 9-9 9-1.49 0-2.89-.36-4.13-1L3 21l1-4.87C3.36 14.89 3 13.49 3 12c0-4.97 4.03-9 9-9s9 4.03 9 9z"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>
        <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight">
          Hey, I'm Ksheeraj's portfolio bot
        </h2>
        <p className="mt-2 text-neutral-400 text-sm sm:text-base">
          Ask me anything about his 11 AI/ML projects — tech stack, results, architecture, or just say hi.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {SUGGESTIONS.map((s) => (
          <button
            key={s.title}
            onClick={() => onPick(s.question)}
            className="group text-left px-4 py-3.5 rounded-xl border border-white/10 bg-white/[0.02] hover:bg-white/[0.05] hover:border-white/20 transition shadow-card"
          >
            <div className="flex items-start gap-3">
              <div className="text-2xl shrink-0 leading-none mt-0.5">{s.emoji}</div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-sm text-neutral-100 truncate">{s.title}</span>
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    className="w-4 h-4 text-neutral-600 group-hover:text-brand-400 group-hover:translate-x-0.5 transition shrink-0"
                  >
                    <path d="M5 12h14m-6-7 7 7-7 7" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </div>
                <div className="text-[13px] text-neutral-400 mt-0.5 line-clamp-1">
                  {s.question}
                </div>
                <div className="text-[11px] text-neutral-600 mt-1">{s.hint}</div>
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
