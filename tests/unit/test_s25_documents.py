"""Each dollar figure in a document must be in a saved report. Every document says that the company is fictional."""

from __future__ import annotations

import json
import re

import pytest

from meridian import paths

ROOT = paths.ROOT
DOCS = [
    *sorted((ROOT / "docs" / "stages" / "25").glob("*.md")),
]


@pytest.fixture(scope="module")
def known(demo25_run):
    found = set()

    def walk(x):
        if isinstance(x, dict):
            [walk(v) for v in x.values()]
        elif isinstance(x, list):
            [walk(v) for v in x]
        elif type(x) is int:
            found.update((abs(x), abs(x) * 100))
        elif isinstance(x, str):
            found.update(int(m.replace(",", "")) * 100 for m in re.findall(r"\$([\d,]+\d)", x))

    for f in demo25_run[1].glob("*/stage-25/*.json"):
        walk(json.loads(f.read_text(encoding="utf-8")))
    return found


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_every_dollar_figure_is_in_a_report(path, known):
    text = path.read_text(encoding="utf-8")
    amounts = {
        m: round(float(m.rstrip("M").replace(",", "")) * (1_000_000 if m.endswith("M") else 1) * 100)
        for m in re.findall(r"\$(\d[\d,]*(?:\.\d+)?M?)", text)
    }
    assert {m for m, cents in amounts.items() if cents not in known} == set()


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_documents_are_honest(path):
    text = path.read_text(encoding="utf-8")
    assert "fictional" in text or "synthetic" in text
    for i in (m.start() for m in re.finditer(r"\$9,500,000|\$9\.5M", text)):
        near = text[max(0, i - 700) : i + 700].lower()
        assert ("full year" in near or "full-year" in near) and "this year" in near, text[i - 80 : i + 80]
    assert "TODO" not in text and "—" not in text


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_links_open_a_file(path):
    for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", path.read_text(encoding="utf-8")):
        assert (path.parent / link).exists(), link
