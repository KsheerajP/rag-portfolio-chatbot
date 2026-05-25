"""Load README markdown files from disk, parse YAML frontmatter, and split
into chunks suitable for embedding.

Also merges in supplementary metadata (year, affiliation, course, tagline)
from `project_metadata.json` so the chatbot can answer questions about WHEN
a project was built and WHERE it was affiliated without needing those facts
in the README itself.

Each chunk:
- Carries metadata (project_name, source_path, language, last_updated,
  description, repo_url, year, affiliation, tagline) so the API can surface
  rich citations.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import frontmatter
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import get_settings


PROJECT_METADATA_PATH = Path(__file__).parent / "project_metadata.json"


@lru_cache(maxsize=1)
def _load_raw_metadata() -> dict[str, Any]:
    if not PROJECT_METADATA_PATH.exists():
        return {}
    try:
        return json.loads(PROJECT_METADATA_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _load_project_metadata() -> dict[str, dict[str, Any]]:
    """Per-project metadata only. Excludes _comment and _global blocks. The
    JSON key is treated as the display name (what visitors see), and may be
    different from the README filename stem.
    """
    raw = _load_raw_metadata()
    return {
        k: v for k, v in raw.items()
        if not k.startswith("_") and isinstance(v, dict)
    }


def _extract_repo_name(url: str) -> str:
    """Extract the repo name from a GitHub URL. Handles:
      - https://github.com/owner/repo.git           → "repo"
      - https://github.com/owner/repo               → "repo"
      - https://github.com/owner/REPO/blob/...      → "REPO"
      - https://github.com/owner/Projects/blob/main/<repo>/README.md → "<repo>"
    """
    if not url:
        return ""
    url = url.split("?")[0].split("#")[0].rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    parts = url.split("/")
    if not parts:
        return ""
    last = parts[-1]
    # Pattern: .../<repo>/README.md   → repo is second-to-last segment.
    if last.lower() in ("readme.md", "readme", "readme.rst", "readme.txt") and len(parts) >= 2:
        return parts[-2]
    return last


def stem_to_display_name() -> dict[str, str]:
    """Map README filename stem → canonical project key (display name) used in
    project_metadata.json.

    We figure out the mapping by inspecting each entry's `github_source` / `github`
    URLs (both share the repo basename with the local README filename). The map
    is built fresh every call (cheap; metadata is small).
    """
    raw = _load_raw_metadata()
    out: dict[str, str] = {}
    for key, val in raw.items():
        if key.startswith("_") or not isinstance(val, dict):
            continue
        # If the JSON key itself matches a README stem, accept it directly.
        out.setdefault(key, key)
        out.setdefault(key.lower(), key)

        links = val.get("links") if isinstance(val.get("links"), dict) else {}
        for link_key in ("github_source", "github"):
            url = links.get(link_key, "")
            if not isinstance(url, str):
                continue
            if "REPLACE_" in url.upper():
                continue
            repo = _extract_repo_name(url)
            if repo:
                out[repo] = key
                out[repo.lower()] = key
    return out


def _resolve_display_name(stem: str) -> str:
    """README filename stem → display name (JSON key). Falls back to stem
    if there is no matching JSON entry."""
    m = stem_to_display_name()
    return m.get(stem) or m.get(stem.lower()) or stem


def global_owner_info() -> dict[str, str]:
    """Top-level _global block: owner LinkedIn, GitHub, resume, etc.

    If `owner_resume` is empty in the JSON and a PDF exists in `backend/static/`
    (any file containing 'resume' or 'cv' in its name), auto-fill the URL with
    the static path. Filter placeholders.
    """
    raw = _load_raw_metadata()
    block = raw.get("_global", {})
    if not isinstance(block, dict):
        return {}
    out = {
        k: str(v).strip()
        for k, v in block.items()
        if not k.startswith("_") and isinstance(v, (str, int))
    }
    # Drop placeholder URLs so the bot doesn't echo them.
    out = {k: v for k, v in out.items() if "REPLACE_" not in v.upper()}

    # If no resume URL set, check for a bundled file under backend/static/.
    if not out.get("owner_resume"):
        static_dir = Path(__file__).parent / "static"
        if static_dir.exists():
            for f in sorted(static_dir.iterdir()):
                if not f.is_file():
                    continue
                if f.suffix.lower() != ".pdf":
                    continue
                name_lc = f.name.lower()
                if "resume" in name_lc or "cv" in name_lc:
                    out["owner_resume"] = f"/static/{f.name}"
                    break
    return out


def reload_project_metadata() -> None:
    """Force a reload of project_metadata.json on next access."""
    _load_raw_metadata.cache_clear()


def _project_extras(project_name: str) -> dict[str, str]:
    meta = _load_project_metadata().get(project_name, {})
    start = str(meta.get("start_date", "")).strip()
    end = str(meta.get("end_date", "")).strip()
    # Derive a single human-readable "when" string for the bot to use naturally.
    if start and end:
        when = f"{start} – {end}"
    else:
        when = start or end
    # Derive year (the END year) for older code paths / display sorting.
    year = ""
    if end:
        # Pull the trailing 4-digit year from a string like "Dec 2025".
        for token in end.split():
            if token.isdigit() and len(token) == 4:
                year = token
                break
    if not year and start:
        for token in start.split():
            if token.isdigit() and len(token) == 4:
                year = token
                break
    # course_number / course_title accept either a string or a list[str].
    # Lists are used for cross-listed or sequence courses, e.g.
    #   "course_number": ["CS 5100", "CS 6770"]
    def _normalize_course(value: Any) -> list[str]:
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        s = str(value or "").strip()
        return [s] if s else []

    numbers = _normalize_course(meta.get("course_number"))
    titles = _normalize_course(meta.get("course_title"))
    course_number = ", ".join(numbers)
    course_title = ", ".join(titles)
    # Pair them positionally when both are arrays of equal length so the bot
    # can say "CS 5100: AI Capstone, CS 6770: AI in HCI" instead of mixing them.
    if numbers and titles and len(numbers) == len(titles):
        course = ", ".join(f"{n}: {t}" for n, t in zip(numbers, titles))
    elif course_number and course_title:
        course = f"{course_number}: {course_title}"
    else:
        course = course_number or course_title

    # Links — accept the full dict, strip empty / placeholder values, keep only
    # string-typed URL-looking values.
    raw_links = meta.get("links", {}) if isinstance(meta.get("links"), dict) else {}
    links: dict[str, str] = {}
    dropped_keys: set[str] = set()
    for k, v in raw_links.items():
        if not isinstance(v, str):
            continue
        key = str(k).strip().lower()
        v = v.strip()
        if not v or "REPLACE_" in v.upper():
            dropped_keys.add(key)
            continue
        links[key] = v

    # If the author's access_note references a link key that got filtered out
    # (e.g. `github_source` is still REPLACE_WITH_PRIVATE_REPO_URL), the bot
    # would otherwise hallucinate a URL to satisfy the note. Suppress the note
    # in that case so the bot doesn't promise something that isn't wired up.
    access_note = str(meta.get("access_note", "")).strip()
    if access_note and dropped_keys:
        note_lc = access_note.lower()
        for missing in dropped_keys:
            if missing in note_lc:
                access_note = ""
                break

    return {
        "start_date": start,
        "end_date": end,
        "when": when,
        "year": year,
        "term": str(meta.get("term", "")).strip(),
        "course_number": course_number,
        "course_title": course_title,
        "course": course,
        "affiliation": str(meta.get("affiliation", "")).strip(),
        "tagline": str(meta.get("tagline", "")).strip(),
        "links": links,
        "access_note": access_note,
    }


def _load_markdown_file(path: Path) -> tuple[str, dict[str, Any]]:
    """Returns (body, metadata) for a single .md file."""
    post = frontmatter.load(path)
    body: str = post.content or ""
    meta: dict[str, Any] = dict(post.metadata or {})
    meta.setdefault("project_name", path.stem)
    meta["source_path"] = str(path)
    return body, meta


def load_documents() -> list[Document]:
    """Read every .md file in READMES_DIR and return one Document per chunk."""
    settings = get_settings()
    readmes_dir = settings.readmes_dir.resolve()
    if not readmes_dir.exists():
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n## ", "\n### ", "\n#### ", "\n\n", "\n", " ", ""],
        length_function=len,
    )

    docs: list[Document] = []
    for md_path in sorted(readmes_dir.rglob("*.md")):
        body, meta = _load_markdown_file(md_path)
        if not body.strip():
            continue
        # The chunk's canonical project_name is now the JSON-side display name
        # (e.g. "AI-Driven Scotland Yard Game Simulation"), looked up via the
        # README filename stem.
        stem = str(meta.get("project_name", md_path.stem))
        project_name = _resolve_display_name(stem)
        extras = _project_extras(project_name)

        prefix_lines = [f"[Project: {project_name}]"]
        if extras["when"]:
            prefix_lines.append(f"When: {extras['when']}")
        if extras["term"]:
            prefix_lines.append(f"Term: {extras['term']}")
        if extras["course"]:
            prefix_lines.append(f"Course: {extras['course']}")
        if extras["affiliation"]:
            prefix_lines.append(f"Affiliation: {extras['affiliation']}")
        if extras["access_note"]:
            prefix_lines.append(f"Access: {extras['access_note']}")
        if extras["links"]:
            link_strs = [f"{k}={v}" for k, v in extras["links"].items()]
            prefix_lines.append(f"Links: {', '.join(link_strs)}")
        prefix = "\n".join(prefix_lines) + "\n"
        prefixed = f"{prefix}{body}"

        # ChromaDB metadata only accepts scalar values, so store the links dict
        # as a JSON-encoded string. Consumers decode via _decode_links().
        links_json = json.dumps(extras["links"]) if extras["links"] else ""

        for chunk_text in splitter.split_text(prefixed):
            docs.append(
                Document(
                    page_content=chunk_text,
                    metadata={
                        "project_name": str(project_name),
                        "source_path": str(meta.get("source_path", "")),
                        "language": str(meta.get("language", "")),
                        "last_updated": str(meta.get("last_updated", "")),
                        "description": str(meta.get("description", "")),
                        "repo_url": str(meta.get("repo_url", "")),
                        "start_date": extras["start_date"],
                        "end_date": extras["end_date"],
                        "when": extras["when"],
                        "year": extras["year"],
                        "term": extras["term"],
                        "course_number": extras["course_number"],
                        "course_title": extras["course_title"],
                        "course": extras["course"],
                        "affiliation": extras["affiliation"],
                        "tagline": extras["tagline"],
                        "access_note": extras["access_note"],
                        "links_json": links_json,
                    },
                )
            )
    return docs


def decode_links(links_json: str) -> dict[str, str]:
    """Inverse of the json.dumps used when ingesting. Returns {} on any failure."""
    if not links_json:
        return {}
    try:
        out = json.loads(links_json)
    except Exception:
        return {}
    if not isinstance(out, dict):
        return {}
    return {str(k): str(v) for k, v in out.items() if v}


def list_projects() -> list[dict[str, Any]]:
    """Distinct project metadata, one row per README file. Used by /projects."""
    settings = get_settings()
    readmes_dir = settings.readmes_dir.resolve()
    if not readmes_dir.exists():
        return []
    out: list[dict[str, Any]] = []
    for md_path in sorted(readmes_dir.rglob("*.md")):
        _, meta = _load_markdown_file(md_path)
        stem = str(meta.get("project_name", md_path.stem))
        name = _resolve_display_name(stem)
        extras = _project_extras(name)
        out.append(
            {
                "project_name": name,
                "description": str(meta.get("description", "")),
                "language": str(meta.get("language", "")),
                "last_updated": str(meta.get("last_updated", "")),
                "repo_url": str(meta.get("repo_url", "")),
                "start_date": extras["start_date"],
                "end_date": extras["end_date"],
                "when": extras["when"],
                "year": extras["year"],
                "term": extras["term"],
                "course_number": extras["course_number"],
                "course_title": extras["course_title"],
                "course": extras["course"],
                "affiliation": extras["affiliation"],
                "tagline": extras["tagline"],
                "links": extras["links"],
                "access_note": extras["access_note"],
            }
        )
    return out
