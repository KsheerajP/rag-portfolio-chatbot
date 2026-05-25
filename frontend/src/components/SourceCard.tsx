import { useState } from "react";
import type { Source } from "../api/chat";

interface Props {
  sources: Source[];
}

export function SourceCards({ sources }: Props) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set());

  if (!sources.length) return null;

  // Collapse same-project chunks into one card.
  const byProject = new Map<string, Source[]>();
  for (const s of sources) {
    const list = byProject.get(s.project_name) ?? [];
    list.push(s);
    byProject.set(s.project_name, list);
  }
  const cards = Array.from(byProject.entries()).map(([project, items]) => {
    const sorted = [...items].sort((a, b) => b.relevance_score - a.relevance_score);
    return {
      project,
      all: sorted,
      maxScore: sorted[0]?.relevance_score ?? 0,
      repo_url: sorted[0]?.repo_url ?? "",
      links: sorted[0]?.links ?? {},
      access_note: sorted[0]?.access_note ?? "",
    };
  });

  const GITHUB_ICON = (
    <svg viewBox="0 0 24 24" fill="currentColor" className="w-3.5 h-3.5">
      <path d="M12 0C5.37 0 0 5.37 0 12c0 5.3 3.44 9.8 8.21 11.39.6.11.82-.26.82-.58v-2.02c-3.34.73-4.04-1.61-4.04-1.61-.55-1.39-1.34-1.76-1.34-1.76-1.09-.74.08-.73.08-.73 1.2.08 1.84 1.24 1.84 1.24 1.07 1.83 2.81 1.3 3.5.99.11-.78.42-1.3.76-1.6-2.67-.3-5.47-1.33-5.47-5.93 0-1.31.47-2.38 1.23-3.22-.12-.3-.54-1.52.12-3.18 0 0 1.01-.32 3.3 1.23a11.5 11.5 0 0 1 6 0c2.29-1.55 3.3-1.23 3.3-1.23.66 1.66.24 2.88.12 3.18.77.84 1.23 1.91 1.23 3.22 0 4.61-2.8 5.63-5.48 5.93.43.37.81 1.1.81 2.22v3.29c0 .32.22.7.83.58A12 12 0 0 0 24 12c0-6.63-5.37-12-12-12z" />
    </svg>
  );

  const LINK_META: Record<string, { label: string; icon: JSX.Element }> = {
    github:          { label: "GitHub",        icon: GITHUB_ICON },
    github_public:   { label: "Public repo",   icon: GITHUB_ICON },
    github_source:   { label: "Source (private)", icon: GITHUB_ICON },
    github_backend:  { label: "Backend repo",  icon: GITHUB_ICON },
    github_frontend: { label: "Frontend repo", icon: GITHUB_ICON },
    github_models:   { label: "Models repo",   icon: GITHUB_ICON },
    demo: {
      label: "Demo",
      icon: (
        <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
          <path
            d="M5 3v18l15-9L5 3z"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      ),
    },
    video: {
      label: "Video",
      icon: (
        <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
          <rect x="3" y="6" width="13" height="12" rx="2" stroke="currentColor" strokeWidth="1.8" />
          <path d="m16 10 5-3v10l-5-3" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      ),
    },
    linkedin: {
      label: "LinkedIn",
      icon: (
        <svg viewBox="0 0 24 24" fill="currentColor" className="w-3.5 h-3.5">
          <path d="M20.5 2h-17A1.5 1.5 0 0 0 2 3.5v17A1.5 1.5 0 0 0 3.5 22h17a1.5 1.5 0 0 0 1.5-1.5v-17A1.5 1.5 0 0 0 20.5 2zM8 19H5v-9h3v9zM6.5 8.7A1.7 1.7 0 1 1 6.5 5.3a1.7 1.7 0 0 1 0 3.4zM19 19h-3v-4.7c0-1.4-.5-2.4-1.7-2.4-1 0-1.5.6-1.8 1.3-.1.2-.1.5-.1.8V19h-3v-9h3v1.3c.4-.6 1.1-1.5 2.7-1.5 2 0 3.5 1.3 3.5 4.1V19z" />
        </svg>
      ),
    },
    paper: {
      label: "Paper",
      icon: (
        <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M14 2v6h6M8 13h8M8 17h6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      ),
    },
    slides: {
      label: "Slides",
      icon: (
        <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
          <rect x="3" y="4" width="18" height="14" rx="2" stroke="currentColor" strokeWidth="1.8" />
          <path d="M9 22h6M12 18v4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      ),
    },
    blog: {
      label: "Blog",
      icon: (
        <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
          <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5v14zM8 7h8M8 11h8" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      ),
    },
    docs: {
      label: "Docs",
      icon: (
        <svg viewBox="0 0 24 24" fill="none" className="w-3.5 h-3.5">
          <path d="M4 4h16v16H4zM8 8h8M8 12h8M8 16h5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      ),
    },
  };

  function toggle(i: number) {
    setExpanded((prev) => {
      const next = new Set(prev);
      next.has(i) ? next.delete(i) : next.add(i);
      return next;
    });
  }

  return (
    <div className="space-y-1.5">
      <div className="flex items-center gap-2 px-1">
        <span className="text-[10px] uppercase tracking-wider text-neutral-500 font-semibold">
          Sources
        </span>
        <span className="text-[10px] text-neutral-600">{cards.length}</span>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {cards.map((c, i) => {
          const isOpen = expanded.has(i);
          const pct = Math.round(Math.min(1, Math.max(0, c.maxScore)) * 100);
          return (
            <div
              key={c.project}
              className={`rounded-lg border border-white/10 bg-white/[0.02] overflow-hidden transition-all ${
                isOpen ? "w-full" : ""
              }`}
            >
              <button
                onClick={() => toggle(i)}
                className="px-2.5 py-1.5 flex items-center gap-2 hover:bg-white/[0.04] transition w-full"
              >
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  className="w-3 h-3 text-neutral-500 shrink-0"
                >
                  <path
                    d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                  <path d="M14 2v6h6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <span className="text-[12px] font-medium text-neutral-200 truncate">
                  {c.project}
                </span>
                <span className="text-[10px] text-neutral-500 tabular-nums">{pct}%</span>
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  className={`w-3 h-3 text-neutral-600 transition-transform ${
                    isOpen ? "rotate-180" : ""
                  }`}
                >
                  <path d="M6 9l6 6 6-6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
              {isOpen && (
                <div className="px-3 pb-3 pt-1 border-t border-white/5 space-y-2 animate-fade-in">
                  {c.all.map((s, j) => (
                    <div key={j} className="text-[12px] text-neutral-300">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-[10px] text-neutral-500">
                          Chunk {j + 1}
                        </span>
                        <div className="flex-1 h-0.5 bg-neutral-800 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-gradient-brand rounded-full"
                            style={{ width: `${Math.round(s.relevance_score * 100)}%` }}
                          />
                        </div>
                        <span className="text-[10px] text-neutral-500 tabular-nums">
                          {Math.round(s.relevance_score * 100)}%
                        </span>
                      </div>
                      <div className="text-neutral-400 leading-relaxed font-mono text-[11px] bg-black/30 rounded p-2 border border-white/5">
                        {s.excerpt}
                      </div>
                    </div>
                  ))}
                  {(Object.keys(c.links).length > 0 || c.repo_url) && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {Object.entries(c.links).map(([k, url]) => {
                        const meta = LINK_META[k] ?? { label: k, icon: null };
                        return (
                          <a
                            key={k}
                            href={url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1.5 text-[11px] text-neutral-300 px-2.5 py-1 rounded-md border border-white/10 bg-white/[0.03] hover:bg-white/[0.08] hover:border-brand-500/40 hover:text-white transition"
                          >
                            {meta.icon}
                            <span>{meta.label}</span>
                          </a>
                        );
                      })}
                      {c.repo_url && !c.links.github && (
                        <a
                          href={c.repo_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1.5 text-[11px] text-neutral-300 px-2.5 py-1 rounded-md border border-white/10 bg-white/[0.03] hover:bg-white/[0.08] hover:border-brand-500/40 hover:text-white transition"
                        >
                          {LINK_META.github.icon}
                          GitHub
                        </a>
                      )}
                    </div>
                  )}
                  {c.access_note && (
                    <div className="text-[11px] text-amber-300/90 bg-amber-950/30 border border-amber-900/40 rounded-md px-2.5 py-1.5 flex items-start gap-1.5 mt-1">
                      <svg viewBox="0 0 24 24" fill="none" className="w-3 h-3 mt-0.5 shrink-0">
                        <path
                          d="M12 2L2 22h20L12 2zM12 9v5m0 4h.01"
                          stroke="currentColor"
                          strokeWidth="1.8"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      </svg>
                      <span>{c.access_note}</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
