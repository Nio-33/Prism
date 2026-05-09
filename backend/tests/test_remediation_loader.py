"""Tests for the frontmatter splitter in app.api.remediations."""

from app.api.remediations import _split_frontmatter


def test_split_frontmatter_extracts_keys() -> None:
    text = """---
check_id: security.hsts
stack: nginx
severity: high
---

## What's broken
Body content here.
"""
    fm, body = _split_frontmatter(text)
    assert fm == {
        "check_id": "security.hsts",
        "stack": "nginx",
        "severity": "high",
    }
    assert body.startswith("## What's broken")


def test_no_frontmatter_returns_empty_dict() -> None:
    text = "## Just markdown\nNo frontmatter here."
    fm, body = _split_frontmatter(text)
    assert fm == {}
    assert body == text


def test_unterminated_frontmatter_returns_empty() -> None:
    text = "---\nstack: nginx\n## body"
    fm, body = _split_frontmatter(text)
    assert fm == {}
    assert body == text


def test_quoted_values_are_stripped() -> None:
    text = '---\ntitle: "quoted value"\n---\nbody\n'
    fm, _ = _split_frontmatter(text)
    assert fm["title"] == "quoted value"


def test_lines_without_colons_are_skipped() -> None:
    text = "---\nvalid: x\nthis line has no colon\nalso_valid: y\n---\nbody\n"
    fm, _ = _split_frontmatter(text)
    assert fm == {"valid": "x", "also_valid": "y"}
