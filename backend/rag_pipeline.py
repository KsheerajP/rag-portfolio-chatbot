"""LangChain-based RAG pipeline with project-aware retrieval.

Key behaviors:
- Detects when the user's question names a specific project; if so, retrieval
  is restricted to that project's chunks via Chroma metadata filtering. This
  eliminates the "Voice-to-PCR answer contaminated with Parkinson's content"
  failure mode.
- Drops chunks below a relevance floor so 0.0-score noise doesn't pollute the
  LLM context.
- Conversation history (last 6 turns) is passed in so follow-ups like
  "what about ems" resolve to the prior project.
- The prompt forbids blending across projects.
"""

from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_core.prompts import PromptTemplate

from config import get_settings
from prompts import SYSTEM_PROMPT, format_history_block
from retriever import get_retriever


RELEVANCE_FLOOR = 0.15


# Manual nickname overrides — phrases visitors might type that don't appear
# verbatim in the project's display name. The value is the README filename stem
# (NOT the long display title) — at startup we resolve it through the
# stem_to_display_name() map so this stays correct even when the display titles
# change in project_metadata.json.
NICKNAMES: dict[str, str] = {
    "medic": "Voice-to-PCR-Assistant-for-EMS",
    "pcr": "Voice-to-PCR-Assistant-for-EMS",
    "ems": "Voice-to-PCR-Assistant-for-EMS",
    "planory": "progresstracker",
    "footsies": "RL-for-2D-Games",
    "grime": "Image-Editing-Application",
    "scotland yard": "AI-Scotland-Yard",
    "parkinson": "Parkinson-Disease-Detection",
    "parkinsons": "Parkinson-Disease-Detection",
    "v2v": "V2V-Communication",
    "gps": "GPS-Precision",
    "tshirt": "T-Shirt-Size-Estimation",
    "t-shirt": "T-Shirt-Size-Estimation",
    "toxicity": "Toxicity-Detector",
}

# Words that are part of project names but too generic to use as triggers alone.
_GENERIC_TOKENS = {
    "and", "for", "of", "the", "a", "an", "to", "in", "on",
    "detection", "system", "application", "assistant", "estimation",
    "communication", "selection", "tracker", "ai", "ml",
}

# Phrases that mean "give me a portfolio-wide overview" — when matched, the
# pipeline skips single-project filtering, retrieves across all projects, and
# bumps k so the LLM has enough material to summarize broadly.
_BROAD_TRIGGERS = (
    "all projects", "your projects", "his projects", "the projects",
    "what projects", "which projects", "list of projects", "list projects",
    "tech stack", "technology stack", "technologies used", "what technologies",
    "languages used", "frameworks used", "tools used", "overall stack",
    "across projects", "across the projects", "across all", "in general",
    "summarize", "summary of", "overview", "portfolio overview",
    "who is", "tell me about ksheeraj", "about him", "his background",
    "experience", "skills",
    "resume", "cv", "curriculum vitae",
    "contact", "reach him", "reach ksheeraj",
)


def _is_broad_question(question: str) -> bool:
    q = question.lower()
    return any(t in q for t in _BROAD_TRIGGERS)


# Subset of broad triggers that specifically mean "I want to see the actual
# technologies used in each project". These get a special per-project retrieval
# so the answer surfaces ML libraries, languages, frameworks from EVERY project
# instead of biasing toward whichever README has the most explicit tech table.
_TECH_STACK_TRIGGERS = (
    "tech stack", "tech stacks", "technology stack", "technologies used",
    "what technologies", "languages used", "frameworks used", "tools used",
    "overall stack", "what does he use", "what does ksheeraj use",
    "his stack", "the stack",
)


def _is_tech_stack_question(question: str) -> bool:
    q = question.lower()
    return any(t in q for t in _TECH_STACK_TRIGGERS)


# User-correction or confusion signals. When the current message looks like the
# user is pushing back on the previous answer, we let the LLM handle it with a
# clarification rule rather than running normal retrieval.
_CORRECTION_TRIGGERS = (
    "why are you", "whya re u", "why r u", "why is it",
    "that's not what", "thats not what", "not what i meant",
    "i meant", "i mean ", "no i ", "wait what",
    "you misunderstood", "you didn't", "you didnt",
    "stop ", "don't ", "dont ",
)


def _is_correction(question: str) -> bool:
    q = question.lower().strip()
    return any(q.startswith(t) or f" {t}" in q for t in _CORRECTION_TRIGGERS)


# Matches the LLM-emitted block at the end of an answer that lists 2-3
# follow-up question suggestions. The prompt instructs the LLM to format it as:
#
#   FOLLOWUPS:
#   - First suggested question?
#   - Second suggested question?
#
# We strip this block out of the user-facing answer and return the bullets
# separately so the frontend can render them as clickable chips.
_FOLLOWUPS_PATTERN = re.compile(
    r"\n*FOLLOWUPS\s*:\s*\n(?P<body>(?:\s*[-•*]\s*.+\n?)+)\s*$",
    re.IGNORECASE,
)
_FOLLOWUP_BULLET = re.compile(r"^\s*[-•*]\s*(.+?)\s*$")


def _extract_followups(answer: str) -> tuple[str, list[str]]:
    """Parse a 'FOLLOWUPS:' block off the end of the answer.

    Returns (clean_answer_without_followups, list_of_suggestions). If the
    LLM didn't emit the block (or emitted it malformed), returns the original
    answer and an empty list — never crashes.
    """
    match = _FOLLOWUPS_PATTERN.search(answer)
    if not match:
        return answer.rstrip(), []

    raw_body = match.group("body")
    suggestions: list[str] = []
    for line in raw_body.splitlines():
        m = _FOLLOWUP_BULLET.match(line)
        if not m:
            continue
        text = m.group(1).strip().strip('"').strip("'")
        if text and text not in suggestions:
            suggestions.append(text)

    clean = answer[: match.start()].rstrip()
    return clean, suggestions[:3]


# Conversational openers / closers that need no retrieval at all.
_GREETING_TRIGGERS = (
    "Hi", "Hello", "Hey", "Yo", "Sup", "Hiya",
    "Good morning", "Good afternoon", "Good evening",
    "Thanks", "Thank you", "Thx", "Ty",
    "Bye", "Goodbye", "Cya", "See you",
    "How are you", "What's up", "Whats up",
    "Who are you", "What can you do", "Help",
)


def _is_greeting(question: str) -> bool:
    q = question.strip().lower().rstrip("?!.,")
    # Match only when the message is short — long messages with "hi" in the middle aren't greetings.
    if len(q.split()) > 5:
        return False
    triggers = [t.lower() for t in _GREETING_TRIGGERS]
    return any(q == t or q.startswith(t + " ") or q.endswith(" " + t) for t in triggers)


def _build_llm() -> BaseChatModel:
    settings = get_settings()
    if settings.llm_provider == "openai":
        if not settings.openai_api_key or settings.openai_api_key == "your_openai_key_here":
            raise RuntimeError("LLM_PROVIDER=openai but OPENAI_API_KEY is not set.")
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.llm_model,
            temperature=0.3,  # bumped from 0.0 so the friendly tone has variation
            max_tokens=500,
            api_key=settings.openai_api_key,
        )

    from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint

    endpoint = HuggingFaceEndpoint(
        repo_id=settings.hf_llm_model,
        task="text-generation",
        max_new_tokens=500,
        temperature=0.0,
    )
    return ChatHuggingFace(llm=endpoint)


class RAGPipeline:
    def __init__(self) -> None:
        self._retriever = get_retriever()
        self._llm = _build_llm()
        self._prompt = PromptTemplate(
            template=SYSTEM_PROMPT,
            input_variables=["context", "question", "history_block"],
        )
        self._aliases = self._build_aliases()

    def _build_aliases(self) -> dict[str, str]:
        """Map lowercase trigger phrases -> canonical project_name (display name).

        Aliases come from three sources:
          1. Auto-derived from each display name (splitting on common separators).
          2. README filename stems (so old-style names like 'AI-Scotland-Yard'
             still resolve to the new display title).
          3. Hand-curated NICKNAMES (medic, footsies, etc.).
        """
        from document_loader import stem_to_display_name

        names = self._retriever.all_project_names()
        name_set = set(names)
        aliases: dict[str, str] = {}

        # 1. Auto-derived from display names.
        for name in names:
            lc = name.lower()
            aliases[lc] = name
            # Split on any non-alphanumeric run — handles dashes, em-dashes,
            # colons, slashes, apostrophes, and whitespace uniformly.
            tokens = [t for t in re.split(r"[^a-z0-9]+", lc) if t and t not in _GENERIC_TOKENS]
            if tokens:
                aliases[" ".join(tokens)] = name
                # adjacent token pairs catch multi-word substrings like "scotland yard"
                for i in range(len(tokens) - 1):
                    aliases.setdefault(f"{tokens[i]} {tokens[i+1]}", name)
                for t in tokens:
                    if len(t) >= 5:
                        aliases.setdefault(t, name)

        # 2. README stems → display name (backward-compatible: queries that
        #    use the old kebab-case names still find the project).
        for stem, display in stem_to_display_name().items():
            if display not in name_set:
                continue
            aliases.setdefault(stem.lower(), display)
            aliases.setdefault(stem.lower().replace("-", " "), display)
            aliases.setdefault(stem.lower().replace("-", ""), display)

        # 3. Manual nicknames. Targets are README stems; resolve to display
        #    names so the alias matches what the retriever has indexed.
        for nick, stem_target in NICKNAMES.items():
            display = stem_to_display_name().get(stem_target, stem_target)
            if display in name_set:
                aliases[nick] = display

        return aliases

    def _detect_project(self, text: str) -> str | None:
        if not text:
            return None
        q = f" {text.lower()} "
        keys = sorted(self._aliases.keys(), key=lambda k: -len(k))
        for k in keys:
            if not k:
                continue
            if f" {k} " in q or f" {k}." in q or f" {k}?" in q or f" {k}," in q:
                return self._aliases[k]
        for k in keys:
            if k and len(k) >= 5 and k in q:
                return self._aliases[k]
        return None

    def _resolve_project(self, question: str, history: list[dict[str, str]] | None) -> str | None:
        """Try the current question first; fall back to recent history."""
        project = self._detect_project(question)
        if project:
            return project
        if history:
            for msg in reversed(history[-6:]):
                project = self._detect_project(msg.get("content", ""))
                if project:
                    return project
        return None

    def _all_project_names_cached(self) -> list[str]:
        if not hasattr(self, "_all_names_cache"):
            self._all_names_cache = self._retriever.all_project_names()
        return self._all_names_cache

    def _portfolio_header(self) -> str:
        from document_loader import global_owner_info, list_projects

        projects = list_projects()
        if not projects:
            return ""

        # Owner-level info — links the bot can hand out for general "how do I
        # reach Ksheeraj / where's his GitHub / LinkedIn" questions.
        owner = global_owner_info()
        owner_lines: list[str] = []
        if owner.get("owner_name"):
            owner_lines.append(f"Owner: {owner['owner_name']}")
        if owner.get("owner_linkedin"):
            owner_lines.append(f"LinkedIn: {owner['owner_linkedin']}")
        if owner.get("owner_github"):
            owner_lines.append(f"GitHub: {owner['owner_github']}")
        if owner.get("owner_email"):
            owner_lines.append(f"Email: {owner['owner_email']}")
        if owner.get("owner_resume"):
            owner_lines.append(f"Resume: {owner['owner_resume']}")
        owner_block = ("Owner info:\n" + "\n".join(f"  {l}" for l in owner_lines) + "\n\n") if owner_lines else ""

        lines = ["Portfolio overview (use when the user asks broad questions like 'what projects', 'tech stack', or 'overview'):"]
        for p in projects:
            bits = [p["project_name"]]
            when_str = p.get("term") or p.get("when") or p.get("year") or ""
            if when_str:
                bits.append(f"[{when_str}]")
            if p.get("affiliation"):
                bits.append(f"— {p['affiliation']}")
            if p.get("course"):
                bits.append(f"({p['course']})")
            if p.get("tagline"):
                bits.append(f"— {p['tagline']}")
            lines.append(f"  • {' '.join(bits)}")
            # Show non-empty links inline.
            links = p.get("links") or {}
            link_strs = [f"{k}: {v}" for k, v in links.items() if v]
            if link_strs:
                lines.append(f"      Links: {' | '.join(link_strs)}")
            if p.get("access_note"):
                lines.append(f"      Access: {p['access_note']}")
        return owner_block + "\n".join(lines) + "\n\n---\n\n"

    def answer(
        self,
        question: str,
        history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()

        # Path A: pure conversational openers — no retrieval needed.
        if _is_greeting(question) and not history:
            project_count = len(self._all_project_names_cached())
            return {
                "answer": (
                    f"Hey! 👋 I'm Ksheeraj's portfolio assistant. I can answer questions about "
                    f"his {project_count} AI/ML projects — things like 'what is MEDIC?', "
                    f"'what tech does GPS Precision use?', or 'what projects use reinforcement learning?'. "
                    f"What would you like to know?"
                ),
                "source_documents": [],
                "scored_documents": [],
                "latency_ms": int((time.perf_counter() - t0) * 1000),
                "detected_project": None,
            }

        # Path B: user is pushing back / correcting / confused. Skip retrieval
        # entirely and let the LLM acknowledge & ask for clarification. The
        # conversation history gives the LLM enough context to say "I think you
        # meant X — should I redo my last answer with Y instead?"
        correction_mode = _is_correction(question) and bool(history)
        if correction_mode:
            scored: list[tuple[Document, float]] = []
            broad = False
            project = None
            tech_stack_mode = False
        else:
            broad = _is_broad_question(question)
            tech_stack_mode = _is_tech_stack_question(question)
            project = None if broad else self._resolve_project(question, history)
            project_in_question = bool(self._detect_project(question))

            retrieval_query = question
            if project and not project_in_question:
                project_phrase = project.replace("-", " ")
                retrieval_query = f"{project_phrase} — {question}"
            elif broad:
                retrieval_query = (
                    f"{question} technologies frameworks programming languages "
                    f"tools libraries domain category"
                )

            if tech_stack_mode and not project:
                # Per-project retrieval — pull the strongest "tech" chunk from
                # every project so the answer can actually enumerate the full
                # stack across the portfolio (PyTorch, Whisper, C, MATLAB, etc.)
                # rather than just whichever README has the most explicit table.
                # Run all 11 project searches in parallel — single sequential
                # loop was costing ~5-6s of wall time.
                tech_query = (
                    "technology stack technologies frameworks libraries "
                    "programming languages tools models"
                )
                project_names = self._all_project_names_cached()
                with ThreadPoolExecutor(max_workers=8) as pool:
                    results = list(pool.map(
                        lambda pname: self._retriever.search_in_project(tech_query, pname, k=2),
                        project_names,
                    ))
                scored = [item for sublist in results for item in sublist]
                scored = [(d, s) for d, s in scored if s >= 0.10]
                scored.sort(key=lambda ds: -ds[1])
            elif project:
                scored = self._retriever.search_in_project(retrieval_query, project, k=8)
            elif broad:
                scored = self._retriever.similarity_search(retrieval_query, k=20)
            else:
                scored = self._retriever.similarity_search(retrieval_query, k=8)

            if not tech_stack_mode:
                scored = [(d, s) for d, s in scored if s >= RELEVANCE_FLOOR]

            # Diversify broad-question results so one project doesn't dominate.
            if broad or tech_stack_mode:
                per_project_cap = 2
                seen: dict[str, int] = {}
                diversified: list[tuple[Document, float]] = []
                for d, s in scored:
                    pn = d.metadata.get("project_name", "?")
                    if seen.get(pn, 0) >= per_project_cap:
                        continue
                    seen[pn] = seen.get(pn, 0) + 1
                    diversified.append((d, s))
                scored = diversified[:20]
            else:
                top_k = get_settings().top_k_results
                scored = scored[: max(top_k, 6) if project else top_k]

        from document_loader import decode_links

        context_blocks: list[str] = []
        _PREFIX_PREFIXES = (
            "[Project: ", "Year: ", "When: ", "Term: ",
            "Course: ", "Affiliation: ", "Access: ", "Links: ",
        )
        for doc, _ in scored:
            md = doc.metadata
            pname = md.get("project_name", "unknown")
            body = doc.page_content
            while body and any(body.startswith(p) for p in _PREFIX_PREFIXES):
                nl = body.find("\n")
                if nl == -1:
                    body = ""
                    break
                body = body[nl + 1 :]
            header_bits = [f"[Project: {pname}]"]
            if md.get("when"):
                header_bits.append(f"When: {md['when']}")
            if md.get("term"):
                header_bits.append(f"Term: {md['term']}")
            if md.get("course"):
                header_bits.append(f"Course: {md['course']}")
            if md.get("affiliation"):
                header_bits.append(f"Affiliation: {md['affiliation']}")
            if md.get("access_note"):
                header_bits.append(f"Access: {md['access_note']}")
            links = decode_links(md.get("links_json", ""))
            if links:
                link_strs = [f"{k}={v}" for k, v in links.items() if v]
                if link_strs:
                    header_bits.append(f"Links: {', '.join(link_strs)}")
            context_blocks.append("\n".join(header_bits) + "\n" + body)
        # Always inject the portfolio header — the LLM uses it for overview
        # questions and ignores it when answering specific-project questions.
        # When retrieval is empty, route to the correct prompt rule depending
        # on whether the user is correcting us (rule G) or just asked something
        # out-of-scope (rule F).
        if context_blocks:
            body = "\n\n---\n\n".join(context_blocks)
        elif correction_mode:
            body = (
                "(USER CORRECTION/CONFUSION DETECTED — apply rule (G): apologize briefly, "
                "acknowledge that your previous answer missed the mark, and ask the user "
                "to clarify what they actually wanted. Reference the prior conversation in "
                "the history above to guess at the right interpretation.)"
            )
        else:
            body = "(no project chunks matched this question — apply the out-of-scope rule.)"
        context = self._portfolio_header() + body

        prompt_text = self._prompt.format(
            context=context,
            question=question,
            history_block=format_history_block(history),
        )

        try:
            response = self._llm.invoke([HumanMessage(content=prompt_text)])
            answer_text = (response.content if hasattr(response, "content") else str(response)).strip()
        except Exception as e:
            raise RuntimeError(f"LLM call failed: {e}") from e

        clean_answer, followups = _extract_followups(answer_text)

        return {
            "answer": clean_answer,
            "source_documents": [d for d, _ in scored],
            "scored_documents": scored,
            "latency_ms": int((time.perf_counter() - t0) * 1000),
            "detected_project": project,
            "suggested_followups": followups,
        }


_pipeline: RAGPipeline | None = None


def get_pipeline() -> RAGPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = RAGPipeline()
    return _pipeline


def reset_pipeline() -> None:
    global _pipeline
    _pipeline = None


def documents_to_sources(
    source_documents: list[Document],
    scored_documents: list[tuple[Document, float]],
) -> list[dict[str, Any]]:
    from document_loader import decode_links

    score_by_content: dict[str, float] = {
        doc.page_content: score for doc, score in scored_documents
    }
    out: list[dict[str, Any]] = []
    for doc in source_documents:
        excerpt = doc.page_content
        # Strip every metadata header line off the front of the excerpt so
        # users see real content, not "[Project: X] When: Sep 2025 ...".
        while excerpt and any(
            excerpt.startswith(p)
            for p in ("[Project: ", "When: ", "Term: ", "Course: ", "Affiliation: ", "Access: ", "Links: ")
        ):
            nl = excerpt.find("\n")
            if nl == -1:
                excerpt = ""
                break
            excerpt = excerpt[nl + 1 :]
        md = doc.metadata
        links = decode_links(md.get("links_json", ""))
        # If repo_url was set by github_fetch but missing from links, add it.
        if md.get("repo_url") and "github" not in links:
            links["github"] = md["repo_url"]
        out.append(
            {
                "project_name": md.get("project_name", "unknown"),
                "excerpt": excerpt[:400].strip(),
                "relevance_score": round(float(score_by_content.get(doc.page_content, 0.0)), 3),
                "repo_url": md.get("repo_url", ""),
                "links": links,
                "access_note": md.get("access_note", ""),
            }
        )
    return out
