import type { EvalMetrics as EvalMetricsType } from "../api/chat";

interface Props {
  metrics: EvalMetricsType;
}

function confidenceTheme(c: number) {
  if (c >= 0.8) return { bar: "from-emerald-500 to-emerald-400", dot: "bg-emerald-400", label: "high", text: "text-emerald-400" };
  if (c >= 0.6) return { bar: "from-amber-500 to-amber-400", dot: "bg-amber-400", label: "moderate", text: "text-amber-400" };
  if (c >= 0.3) return { bar: "from-orange-500 to-orange-400", dot: "bg-orange-400", label: "low", text: "text-orange-400" };
  return { bar: "from-red-500 to-red-400", dot: "bg-red-400", label: "very low", text: "text-red-400" };
}

export function EvalMetricsBar({ metrics }: Props) {
  const conf = Math.min(1, Math.max(0, metrics.confidence));
  const pct = Math.round(conf * 100);
  const t = confidenceTheme(conf);

  return (
    <div className="rounded-lg border border-white/5 bg-white/[0.02] px-3 py-2 space-y-1.5">
      <div className="flex items-center gap-2">
        <span className={`w-1.5 h-1.5 rounded-full ${t.dot}`} />
        <span className="text-[11px] text-neutral-400 font-medium uppercase tracking-wider">
          confidence
        </span>
        <div className="flex-1 h-1 bg-neutral-800 rounded-full overflow-hidden">
          <div
            className={`h-full bg-gradient-to-r ${t.bar} rounded-full transition-all`}
            style={{ width: `${pct}%` }}
          />
        </div>
        <span className={`${t.text} text-[11px] font-semibold tabular-nums w-8 text-right`}>
          {pct}%
        </span>
      </div>
      <div className="flex items-center gap-2 text-[10px] text-neutral-500 pl-3.5">
        <span className={t.text}>{t.label}</span>
        <span className="text-neutral-700">·</span>
        <span>{metrics.source_count} project{metrics.source_count === 1 ? "" : "s"}</span>
        <span className="text-neutral-700">·</span>
        <span className="tabular-nums">{(metrics.latency_ms / 1000).toFixed(1)}s</span>
        {metrics.has_metrics && (
          <>
            <span className="text-neutral-700">·</span>
            <span className="text-emerald-400 flex items-center gap-0.5">
              <svg viewBox="0 0 24 24" fill="none" className="w-2.5 h-2.5">
                <path
                  d="M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0zm6 0l2 2 4-4"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              metrics included
            </span>
          </>
        )}
      </div>
    </div>
  );
}
