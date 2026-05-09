"""Remediation card endpoint.

Cards live as Markdown files at `app/remediations/library/<check_id>/<stack>.md`.
We read them at request time — no DB seed step. The library is the repo;
contributing a new card is a PR. Frontmatter is a YAML-ish header at the top.

Fallback hierarchy: stack-specific → "generic" within the same check_id →
404. The frontend should send a `?stack=` hint inferred from the tech-stack
check; if absent, generic is returned.
"""

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter(prefix="/api/remediations", tags=["remediations"])

LIBRARY_ROOT = Path(__file__).resolve().parent.parent / "remediations" / "library"


class RemediationCard(BaseModel):
    check_id: str
    stack: str
    severity: str | None = None
    last_reviewed: str | None = None
    body_markdown: str


@router.get("/{check_id}", response_model=RemediationCard)
async def get_remediation(
    check_id: str,
    stack: str = Query(default="generic"),
) -> RemediationCard:
    safe_check = _safe_path_segment(check_id)
    safe_stack = _safe_path_segment(stack)
    folder = LIBRARY_ROOT / safe_check
    if not folder.is_dir():
        raise HTTPException(status_code=404, detail=f"no remediations for {check_id}")

    for candidate in (safe_stack, "generic"):
        path = folder / f"{candidate}.md"
        if path.is_file():
            return _parse_card(path, check_id)
    raise HTTPException(
        status_code=404,
        detail=f"no remediation for {check_id} on stack {stack} or generic fallback",
    )


@router.get("", response_model=list[str])
async def list_check_ids() -> list[str]:
    """List check_ids that have at least one remediation card."""
    if not LIBRARY_ROOT.is_dir():
        return []
    return sorted(p.name for p in LIBRARY_ROOT.iterdir() if p.is_dir())


def _safe_path_segment(s: str) -> str:
    if not s or any(c in s for c in ("/", "\\", "..", "\x00")):
        raise HTTPException(status_code=400, detail="invalid path segment")
    return s


def _parse_card(path: Path, check_id: str) -> RemediationCard:
    text = path.read_text(encoding="utf-8")
    frontmatter, body = _split_frontmatter(text)
    stack = frontmatter.get("stack", path.stem)
    return RemediationCard(
        check_id=check_id,
        stack=stack,
        severity=frontmatter.get("severity"),
        last_reviewed=frontmatter.get("last_reviewed"),
        body_markdown=body,
    )


def _split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    raw = parts[1]
    body = parts[2].lstrip("\n")
    fm: dict[str, Any] = {}
    for line in raw.splitlines():
        if ":" not in line:
            continue
        k, _, v = line.partition(":")
        fm[k.strip()] = v.strip().strip('"')
    return fm, body
