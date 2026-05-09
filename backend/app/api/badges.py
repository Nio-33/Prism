"""Badge SVG endpoint.

Returns an SVG with the latest grade for a domain. Two variants:
  - minimal (default) — "prism A+" pill
  - full — pill plus per-category mini bars

Cached at the CDN edge for 5 minutes (Cache-Control). The badge always reads
the denormalized columns on `domains` so we do exactly one indexed PK lookup
per request.
"""

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.connection import get_session
from app.db.models import Domain

router = APIRouter(prefix="/api", tags=["badges"])

# Letter → fill color (hex). Keep in sync with the dashboard category palette.
GRADE_COLORS = {
    "A+": "#00C896",
    "A": "#00C896",
    "A-": "#3DD68C",
    "B+": "#A4DE02",
    "B": "#E8FF52",
    "B-": "#FFD050",
    "C+": "#FFB04C",
    "C": "#FF8C42",
    "C-": "#FF6B3D",
    "D": "#E84855",
    "F": "#B30000",
}


@router.get("/badge/{domain}.svg")
async def badge(
    domain: str,
    variant: str = Query(default="minimal", pattern="^(minimal|full)$"),
    session: AsyncSession = Depends(get_session),
) -> Response:
    row = await session.get(Domain, domain)
    grade = row.latest_grade if row else None
    color = GRADE_COLORS.get(grade or "", "#444")
    label_text = grade if grade else "?"

    if variant == "full" and row and row.latest_category_scores:
        svg = _full_svg(domain, label_text, color, row.latest_category_scores)
    else:
        svg = _minimal_svg(label_text, color)

    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=300, s-maxage=300"},
    )


def _minimal_svg(label: str, color: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="120" height="28" role="img">
  <rect width="68" height="28" fill="#0A0A0F"/>
  <rect x="68" width="52" height="28" fill="{color}"/>
  <g fill="#fff" font-family="-apple-system,Segoe UI,Roboto,sans-serif" font-size="13" font-weight="600">
    <text x="34" y="19" text-anchor="middle">prism</text>
  </g>
  <g fill="#0A0A0F" font-family="-apple-system,Segoe UI,Roboto,sans-serif" font-size="14" font-weight="700">
    <text x="94" y="20" text-anchor="middle">{label}</text>
  </g>
</svg>"""


def _full_svg(domain: str, label: str, color: str, cats: dict) -> str:
    bars = ""
    x = 12
    bar_w = 20
    for cat in ("security", "performance", "infrastructure", "hygiene"):
        score = cats.get(cat, 0)
        h = max(2, int(36 * (score / 100)))
        y = 60 - h
        bar_color = GRADE_COLORS.get("A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "F")
        bars += f'<rect x="{x}" y="{y}" width="{bar_w - 4}" height="{h}" fill="{bar_color or "#888"}"/>'
        x += bar_w
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="200" height="76" role="img">
  <rect width="200" height="76" fill="#0A0A0F"/>
  <text x="12" y="20" fill="#E8FF52" font-family="-apple-system,Segoe UI,Roboto,sans-serif" font-size="11" font-weight="600">PRISM</text>
  <text x="190" y="20" text-anchor="end" fill="{color}" font-family="-apple-system,Segoe UI,Roboto,sans-serif" font-size="20" font-weight="700">{label}</text>
  {bars}
</svg>"""
