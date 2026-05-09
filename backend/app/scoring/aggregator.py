"""Aggregate per-check scores into category scores and an overall.

Rules:
  - Within a category, scores are weighted by each check's `weight`.
  - A critical-severity FAIL caps the category at 70. (PRD: "a missing TLS cert
    cannot be averaged away by perfect headers.")
  - A check in `error` status is **excluded** from the category — error means
    "we couldn't determine," not "this failed." Otherwise a single broken
    probe (Lighthouse subprocess crash, DNS timeout) would tank the score
    misleadingly. The dashboard surfaces errored checks separately so they
    aren't silently hidden.
  - The overall is the weighted sum across categories that actually ran at
    least one non-error check. Categories with zero contributing checks are
    excluded so a v1 scan with only security checks doesn't get an inflated
    overall, and a scan whose only check in a category errored doesn't get
    falsely tanked.
"""

from app.checks.base import BaseCheck, Category, CheckResult, Severity, Status
from app.checks.registry import all_checks
from app.scoring.weights import CATEGORY_WEIGHTS

CRITICAL_FAIL_CAP = 70


def aggregate_category(
    category: Category,
    results: list[CheckResult],
    checks_by_id: dict[str, BaseCheck],
) -> int | None:
    """Returns the weighted category score, or None if no non-error checks ran."""
    relevant_all = [
        r for r in results
        if r.check_id in checks_by_id and checks_by_id[r.check_id].category == category
    ]
    if not relevant_all:
        return None

    # Errors are excluded from scoring — see module docstring.
    relevant = [r for r in relevant_all if _status_of(r) is not Status.ERROR]
    if not relevant:
        return None

    total_weight = 0.0
    weighted_sum = 0.0
    has_critical_failure = False

    for r in relevant:
        check = checks_by_id[r.check_id]
        total_weight += check.weight
        weighted_sum += check.weight * r.score
        if _status_of(r) is Status.FAIL and check.severity_when_failed == Severity.CRITICAL:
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
    """Returns (overall_score, {category_name: score}). Excludes empty categories
    and categories whose only check errored."""
    checks_by_id = {c.id: c for c in all_checks()}

    category_scores: dict[Category, int] = {}
    for category in Category:
        score = aggregate_category(category, results, checks_by_id)
        if score is not None:
            category_scores[category] = score

    overall = aggregate_overall(category_scores)
    return overall, {cat.value: score for cat, score in category_scores.items()}


def _status_of(r: CheckResult) -> Status:
    return r.status if isinstance(r.status, Status) else Status(r.status)
