# Portfolio RAG Chatbot

A production-grade Retrieval-Augmented Generation chatbot that answers questions about [Ksheeraj Prakash](https://github.com/KsheerajP)'s AI/ML project portfolio. READMEs are fetched from 11 GitHub repos, chunked, embedded into ChromaDB, and queried through a LangChain pipeline backed by OpenAI's `gpt-3.5-turbo`.

> **Live demo:** *fill in your Vercel URL once deployed*

---

## Architecture

```
       ┌──────────────────────────┐         ┌─────────────────────────────┐
       │  React + Vite + TS UI    │  HTTPS  │   FastAPI backend           │
       │  (Vercel, static CDN)    │ ──────► │   (Render.com, Docker)      │
       └──────────────────────────┘         └───────────────┬─────────────┘
                                                            │
                                          ┌─────────────────┴────────────────┐
                                          │   RAG pipeline (LangChain)        │
                                          │   • Project-aware retrieval       │
                                          │   • MMR + metadata filtering      │
                                          │   • Conversation memory           │
                                          │   • Query enrichment              │
                                          └──┬──────────────┬─────────────────┘
                                             │              │
                                  ┌──────────▼────┐  ┌──────▼──────────┐
                                  │  ChromaDB     │  │  OpenAI API     │
                                  │  (666 chunks) │  │  • embeddings   │
                                  └───────────────┘  │  • chat         │
                                                     └─────────────────┘
                                  ┌───────────────────────────────┐
                                  │  SQLite query log             │
                                  │  → /metrics/summary endpoint  │
                                  └───────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, TypeScript 5, Vite 5, Tailwind CSS 3 |
| Backend | FastAPI 0.115, Python 3.11, Uvicorn |
| RAG framework | LangChain 0.3 (RetrievalQA, RecursiveCharacterTextSplitter) |
| Vector DB | ChromaDB 0.5 (persistent, MMR + metadata filter) |
| Embeddings | OpenAI `text-embedding-3-small` |
| LLM | OpenAI `gpt-3.5-turbo` (temperature 0.0) |
| Observability | SQLite query log + `/metrics/summary` aggregates |
| Deploy | Render.com (backend, Docker) + Vercel (frontend) |

## Engineering Highlights

These are the parts worth talking about in interviews.

### 1. Project-aware retrieval
A naive RAG over portfolio READMEs leaks content between projects (e.g. a question about Voice-to-PCR pulls Parkinson chunks because both mention "voice"). The pipeline mitigates this with three layered defenses:

- **Project-name detection** — every question is matched against an alias index built from project names + manual nicknames (e.g. `medic` → `Voice-to-PCR-Assistant-for-EMS`).
- **Metadata-filtered retrieval** — when a project is detected, ChromaDB's `filter` parameter restricts the search to that project's chunks.
- **Conversation memory + query enrichment** — follow-ups like "what tech does it use" inherit the project from prior turns and get the project name prepended to the embedding query so vague follow-ups still retrieve relevant chunks.

See [`backend/rag_pipeline.py`](backend/rag_pipeline.py) for the implementation.

### 2. Evaluation instrumentation
Every `/chat` response includes per-query metrics: `retrieval_score`, `source_count`, `has_metrics`, `confidence`, `latency_ms`. Every query is persisted to SQLite, surfaced via `/metrics/summary` (total queries, mean confidence, weakest retrievals, top-cited projects). This is what "shipping evals, not just features" looks like in practice. See [`backend/evaluator.py`](backend/evaluator.py) and [`backend/db.py`](backend/db.py).

### 3. Anti-hallucination prompt
Temperature 0.0 + a prompt that forbids cross-project blending and instructs the LLM to literally say *"I don't have enough information about that in the project documentation"* when retrieval is empty. The prompt is at the top of [`backend/rag_pipeline.py`](backend/rag_pipeline.py).

### 4. Provider-agnostic
`LLM_PROVIDER` env var switches the entire stack between OpenAI and HuggingFace. The retriever, prompt template, and chain are unchanged. See [`backend/embeddings.py`](backend/embeddings.py).

---

## Local Development

### Prerequisites
- Python 3.11 (`brew install python@3.11`)
- Node.js 20+
- An OpenAI API key
- A GitHub Personal Access Token (for fetching READMEs from your own repos)

### First-time setup

```bash
git clone <this-repo>
cd rag-portfolio-chatbot

# 1. Backend
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cd ..
cp .env.example .env
# Edit .env — fill in OPENAI_API_KEY, GITHUB_PAT, GITHUB_USERNAME

# 3. Edit backend/repos.txt — replace YOUR_GITHUB_USERNAME, list your repos

# 4. Fetch your READMEs
cd backend
python github_fetch.py

# 5. Frontend deps
cd ../frontend
npm install
```

### Running

```bash
# From project root — one command, both servers
./start.sh
# (or double-click start.command on macOS)
```

Open http://localhost:5173.

### Refreshing content

When you edit a README on GitHub:

```bash
cd backend && source .venv/bin/activate
python github_fetch.py
curl -X POST http://localhost:8000/reload
```

### Tuning the answer style (the prompt)

How the bot phrases its answers is controlled entirely by [`backend/prompts.py`](backend/prompts.py). That file has one big string ([`SYSTEM_PROMPT`](backend/prompts.py)) with an inline guide at the top explaining how to change tone, length, format, persona, and refusal rules.

Common tweaks:

| Want this... | Edit this section of `SYSTEM_PROMPT` |
|--------------|-------------------------------------|
| Shorter answers | Change `Default length: 3-6 sentences` → `Keep answers under 3 sentences.` |
| Bullet point format | Change `compact comma-separated list` → `Always format technologies as bullet points.` |
| First-person voice | Reword instructions ("I built X" instead of "the system uses X") |
| Friendlier tone | Add `Use a warm, conversational tone.` to ANSWER STYLE |
| Block "I don't know" | Change refusal line — e.g. "If unsure, list what IS known and flag the gap." |

After editing, `uvicorn --reload` auto-picks up the change (no restart needed). Test with a few questions to confirm the new behavior.

### Switching to Pinecone (when ready)

ChromaDB is the default. To switch to Pinecone (managed vector DB — needed for cleanest production deploy):

1. Sign up at [pinecone.io](https://www.pinecone.io) (free Starter plan, 100K vectors).
2. Copy your API key from the Pinecone console → **API Keys**.
3. In `.env`, set:
   ```
   VECTOR_STORE=pinecone
   PINECONE_API_KEY=pcsk_...your_real_key...
   ```
4. Restart the backend. The index auto-creates on first boot. Then run `curl -X POST localhost:8000/reload` to push your 666 chunks into Pinecone.

---

## Deployment

### Backend → Render.com

1. Push this repo to GitHub.
2. Go to [render.com](https://render.com), create an account, click **New +** → **Blueprint**.
3. Connect your GitHub repo. Render detects [`render.yaml`](render.yaml) automatically.
4. In the Render dashboard for the service:
   - Add env var **`OPENAI_API_KEY`** → your OpenAI key.
   - Add env var **`CORS_ORIGINS`** → your Vercel domain (e.g. `https://your-bot.vercel.app`).
5. First deploy takes ~5 minutes (image build + dependency install + initial Chroma embedding).
6. Note the service URL — it looks like `https://rag-portfolio-chatbot-backend.onrender.com`.

> **Free tier note:** Render free services spin down after 15 minutes of inactivity. First request after that takes ~30 seconds to wake up. Acceptable for a portfolio demo. To eliminate cold starts, upgrade to the $7/mo Starter plan.

### Frontend → Vercel

1. Go to [vercel.com](https://vercel.com), import the same GitHub repo.
2. Set **Root Directory** to `frontend`. Vercel auto-detects Vite from [`frontend/vercel.json`](frontend/vercel.json).
3. Add env var **`VITE_API_URL`** → your Render backend URL (no trailing slash).
4. Deploy. First build takes ~2 minutes; subsequent pushes deploy in ~30 seconds.

### Verifying the live stack

```bash
curl https://your-render-backend.onrender.com/health
# {"status":"ok","doc_count":666,"chroma_ok":true,...}
```

Then open your Vercel URL and ask a question. If the chatbot returns answers with citations, you're done.

### Updating content in production

Two options:

**Option A — recommended.** Update READMEs on GitHub, then rerun `github_fetch.py` locally, commit the updated `.md` files in `backend/data/readmes/`, push. Render auto-deploys; the new Chroma collection rebuilds on startup.

**Option B.** Add `GITHUB_PAT` and `GITHUB_USERNAME` to Render env vars and hit `/reload` against the live backend — backend re-fetches from GitHub and rebuilds the index in-place.

---

## API Reference

| Method | Path | Purpose |
|--------|------|---------|
| `GET`  | `/health` | doc count + LLM provider + chroma status |
| `GET`  | `/projects` | indexed project metadata |
| `POST` | `/chat` | `{message, conversation_history}` → answer, sources, eval metrics |
| `POST` | `/reload` | rebuild Chroma from disk |
| `GET`  | `/metrics/summary` | aggregate stats across all logged queries |

`/chat` response shape:

```json
{
  "answer": "string",
  "sources": [
    { "project_name": "string", "excerpt": "string", "relevance_score": 0.42, "repo_url": "string" }
  ],
  "eval_metrics": {
    "retrieval_score": 0.39,
    "confidence": 0.82,
    "source_count": 1,
    "response_length": 87,
    "has_metrics": true,
    "latency_ms": 1813
  },
  "detected_project": "GPS-Precision"
}
```

## Project Structure

```
rag-portfolio-chatbot/
├── backend/                  # FastAPI + LangChain
│   ├── main.py              # routes, CORS, middleware
│   ├── rag_pipeline.py      # RetrievalQA + project detection + history
│   ├── retriever.py         # ChromaDB wrapper + MMR + metadata filter
│   ├── document_loader.py   # markdown frontmatter + chunking
│   ├── embeddings.py        # OpenAI / HF factory
│   ├── evaluator.py         # per-query metrics
│   ├── db.py                # SQLite query log
│   ├── github_fetch.py      # PAT-authenticated README puller
│   ├── config.py            # Pydantic settings
│   ├── repos.txt            # curated repo list
│   ├── data/readmes/        # baked-in markdown for the deploy artifact
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # React + Vite + TS + Tailwind
│   ├── src/components/
│   │   ├── ChatWindow.tsx
│   │   ├── MessageBubble.tsx
│   │   ├── SourceCard.tsx   # collapsible per-project citations
│   │   └── EvalMetrics.tsx  # confidence bar
│   ├── src/api/chat.ts
│   └── vercel.json
├── render.yaml              # Render Blueprint
├── start.sh / start.command # one-click local launcher
└── README.md (this file)
```

---

## Resume Bullet Suggestions

Pick the ones that match your strongest claims. Copy verbatim or tweak.

> **Portfolio RAG Chatbot** — Python, FastAPI, LangChain, ChromaDB, OpenAI, React, TypeScript, Docker, Vercel, Render
>
> • Built a production-grade Retrieval-Augmented Generation chatbot over 11 personal AI/ML project READMEs (666 chunks indexed); deployed full-stack on Vercel + Render with one-command local startup.
>
> • Designed project-aware retrieval combining ChromaDB metadata filtering, a project-name alias index, and conversation-memory-driven query enrichment — eliminated cross-project answer contamination observed in baseline LangChain RetrievalQA.
>
> • Instrumented the pipeline with per-query evaluation metrics (retrieval score, confidence, latency, has-metrics regex) persisted to SQLite; exposed aggregate observability via a `/metrics/summary` endpoint.
>
> • Authored a provider-agnostic LLM/embedding factory (OpenAI ↔ HuggingFace) gated by a single env var; reduced model migration cost from a refactor to a config change.
>
> • Shipped with a Docker-based Render Blueprint and Vercel deploy config, hands-free CI from `git push` to production; ~150 KB minified frontend, sub-2-second answer latency.

---

## Roadmap / Known Limitations

- No reranker (e.g. Cohere rerank) — retrieval is embedding-similarity + MMR only.
- Single-hop retrieval — no query rewriting or multi-step reasoning for complex questions.
- Conversation memory is naive last-6-turn injection, not summarized.
- Render free tier cold-starts add ~30s latency to the first request after idle.

## License

MIT — see [LICENSE](LICENSE).
