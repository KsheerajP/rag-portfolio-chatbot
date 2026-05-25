import os
from pathlib import Path

import pytest


@pytest.fixture
def readmes_dir(tmp_path, monkeypatch):
    d = tmp_path / "readmes"
    d.mkdir()
    sample = """---
project_name: SampleProject
description: 'a sample'
language: Python
last_updated: 2025-01-01T00:00:00Z
---

# Sample
""" + ("This is some content. " * 200)
    (d / "SampleProject.md").write_text(sample)

    monkeypatch.setenv("READMES_DIR", str(d))
    from config import get_settings

    get_settings.cache_clear() if hasattr(get_settings, "cache_clear") else None
    import config

    config._settings = None
    return d


def test_chunks_have_project_prefix(readmes_dir):
    from document_loader import load_documents

    docs = load_documents()
    assert len(docs) > 0
    for d in docs:
        assert d.page_content.startswith("[Project: SampleProject]")
        assert d.metadata["project_name"] == "SampleProject"


def test_chunk_size_bounded(readmes_dir):
    from document_loader import load_documents

    docs = load_documents()
    for d in docs:
        assert len(d.page_content) <= 1000
