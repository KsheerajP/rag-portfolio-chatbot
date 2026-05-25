"""Pull README + basic metadata from a curated list of GitHub repos.

Reads `repos.txt`, hits the GitHub API with a Personal Access Token, and
writes one markdown file per repo into `data/readmes/` with YAML frontmatter
containing project metadata. Safe to re-run — overwrites existing files.

Usage:
    python github_fetch.py
"""

from __future__ import annotations

import base64
import sys
from pathlib import Path

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from config import get_settings


GITHUB_API = "https://api.github.com"
REPOS_FILE = Path(__file__).parent / "repos.txt"


class GitHubAPIError(Exception):
    pass


def _read_repo_list() -> list[str]:
    if not REPOS_FILE.exists():
        raise FileNotFoundError(f"Missing repo list: {REPOS_FILE}")
    out: list[str] = []
    for raw in REPOS_FILE.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "YOUR_GITHUB_USERNAME" in line:
            print(f"  skip (placeholder): {line}")
            continue
        out.append(line)
    return out


@retry(
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(GitHubAPIError),
    reraise=True,
)
def _get(client: httpx.Client, path: str) -> dict:
    r = client.get(path)
    if r.status_code == 404:
        raise GitHubAPIError(f"404: {path}")
    if r.status_code in (403, 429):
        raise GitHubAPIError(f"{r.status_code} rate-limited: {path}")
    if r.status_code >= 400:
        raise GitHubAPIError(f"{r.status_code}: {r.text[:200]}")
    return r.json()


def _build_frontmatter(repo_meta: dict, project_name: str) -> str:
    desc = (repo_meta.get("description") or "").replace("\n", " ").strip()
    language = repo_meta.get("language") or "unknown"
    pushed_at = repo_meta.get("pushed_at") or ""
    html_url = repo_meta.get("html_url") or ""
    return (
        "---\n"
        f"project_name: {project_name}\n"
        f"description: {desc!r}\n"
        f"language: {language}\n"
        f"last_updated: {pushed_at}\n"
        f"repo_url: {html_url}\n"
        "---\n\n"
    )


def fetch_all() -> int:
    """Fetch all repos listed in repos.txt. Returns count written."""
    settings = get_settings()
    if not settings.github_pat or settings.github_pat == "your_github_pat_here":
        print("ERROR: GITHUB_PAT not set in .env", file=sys.stderr)
        sys.exit(1)

    repos = _read_repo_list()
    if not repos:
        print("No repos to fetch (repos.txt is empty or all placeholders).")
        return 0

    readmes_dir = settings.readmes_dir.resolve()
    readmes_dir.mkdir(parents=True, exist_ok=True)

    headers = {
        "Authorization": f"Bearer {settings.github_pat}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "rag-portfolio-chatbot",
    }

    written = 0
    print(f"\nFetching {len(repos)} repos -> {readmes_dir}\n")
    print(f"{'repo':<45} {'status':<12} bytes")
    print("-" * 70)

    with httpx.Client(base_url=GITHUB_API, headers=headers, timeout=30.0) as client:
        for slug in repos:
            try:
                readme = _get(client, f"/repos/{slug}/readme")
                meta = _get(client, f"/repos/{slug}")
            except GitHubAPIError as e:
                print(f"{slug:<45} {'ERROR':<12} {e}")
                continue

            content_b64 = readme.get("content", "")
            try:
                body = base64.b64decode(content_b64).decode("utf-8")
            except Exception as e:
                print(f"{slug:<45} {'DECODE ERR':<12} {e}")
                continue

            project_name = slug.split("/", 1)[1]
            frontmatter = _build_frontmatter(meta, project_name)
            full = frontmatter + body

            out_path = readmes_dir / f"{project_name}.md"
            out_path.write_text(full, encoding="utf-8")
            written += 1
            print(f"{slug:<45} {'OK':<12} {len(full)}")

    print(f"\nWrote {written} README(s) to {readmes_dir}\n")
    return written


if __name__ == "__main__":
    fetch_all()
