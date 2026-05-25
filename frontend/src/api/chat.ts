// In dev: defaults to localhost:8000.
// In prod: set VITE_API_URL in Vercel project env vars to your Render backend URL.
const API_BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "")
  ?? "http://localhost:8000";

export interface Source {
  project_name: string;
  excerpt: string;
  relevance_score: number;
  repo_url: string;
  links?: Record<string, string>;
  access_note?: string;
}

export interface EvalMetrics {
  retrieval_score: number;
  source_count: number;
  response_length: number;
  has_metrics: boolean;
  confidence: number;
  latency_ms: number;
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
  eval_metrics: EvalMetrics;
  detected_project?: string | null;
  suggested_followups?: string[];
}

export interface ChatHistoryEntry {
  role: "user" | "assistant";
  content: string;
}

export async function sendChat(
  message: string,
  history: ChatHistoryEntry[] = []
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, conversation_history: history }),
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Chat failed (${res.status}): ${text}`);
  }
  return res.json();
}

/**
 * Resolves a path-only URL (e.g. "/static/resume.pdf") against the backend host
 * so the link works in production. Full URLs pass through unchanged.
 */
export function resolveApiUrl(url: string): string {
  if (!url) return url;
  if (/^[a-z]+:\/\//i.test(url) || url.startsWith("mailto:") || url.startsWith("tel:")) {
    return url;
  }
  if (url.startsWith("/")) {
    return `${API_BASE}${url}`;
  }
  return url;
}

