"""Aggregate per-check scores into category scores and an overall.

Rules:
  - Within a category, scores are weighted by each check's `weight`.
  - A critical-severity FAIL or ERROR caps the category at 70. This is in the
    PRD: "a missing TLS cert cannot be averaged away by perfect headers."
  - The overall is the weighted sum across categories that actually ran at
    least one check. Categories with zero checks are excluded so a v1 scan
    with only security checks doesn't get an inflated overall.
"""

from app.checks.base import BaseCheck, Category, CheckResult, Severity, Status
from app.checks.registry import all_checks
from app.scoring.weights import CATEGORY_WEIGHTS

CRITICAL_FAIL_CAP = 70
TERMINAL_FAILURE_STATUSES = {Status.FAIL, Status.ERROR}


def aggregate_category(
    category: Category,
    results: list[CheckResult],
    checks_by_id: dict[str, BaseCheck],
) -> int | None:
    """Returns the weighted category score, or None if no checks ran."""
    relevant = [
        r for r in results
        if r.check_id in checks_by_id and checks_by_id[r.check_id].category == category
    ]
    if not relevant:
        return None

    total_weight = 0.0
    weighted_sum = 0.0
    has_critical_failure = False

    for r in relevant:
        check = checks_by_id[r.check_id]
        total_weight += check.weight
        weighted_sum += check.weight * r.score

        status = r.status if isinstance(r.status, Status) else Status(r.status)
        if status in TERMINAL_FAILURE_STATUSES and check.severity_when_failed == Severity.CRITICAL:
            has_critical_failure = True

    score = round(weighted_sum / total_weight) if total_weight else 100
    if has_critical_failure:
        score = min(score, CRITICAL_FAIL_CAP)
    return max(0, min(100, score))


def aggregate_overall(category_scores: dict[Category, int]) -> int:
    """Weighted average across categories that actually ran. Empty → 100."""
    if not category_scores:
        return 100
    total_weight = sum(CATEGORY_WEIGHTS[cat] for cat in category_scores)
    weighted_sum = sum(CATEGORY_WEIGHTS[cat] * score for cat, score in category_scores.items())
    return round(weighted_sum / total_weight) if total_weight else 100


def compute_scores(results: list[CheckResult]) -> tuple[int, dict[str, int]]:
    """Returns (overall_score, {category_name: score}). Excludes empty categories."""
    checks_by_id = {c.id: c for c in all_checks()}

    category_scores: dict[Category, int] = {}
    for category in Category:
        score = aggregate_category(category, results, checks_by_id)
        if score is not None:
            category_scores[category] = score

    overall = aggregate_overall(category_scores)
    return overall, {cat.value: score for cat, score in category_scores.items()}
