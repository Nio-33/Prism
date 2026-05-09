from unittest.mock import patch

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.scoring.aggregator import aggregate_category, aggregate_overall, compute_scores


class _FakeCheck(BaseCheck):
    def __init__(
        self,
        check_id: str,
        category: Category,
        weight: float,
        severity_when_failed: Severity = Severity.MEDIUM,
    ) -> None:
        self.id = check_id
        self.category = category
        self.weight = weight
        self.severity_when_failed = severity_when_failed
        self.name = check_id
        self.description = ""

    async def run(self, target: ScanTarget) -> CheckResult:  # pragma: no cover
        raise NotImplementedError


def _result(check_id: str, score: int, status: Status = Status.PASS) -> CheckResult:
    return CheckResult(
        check_id=check_id,
        status=status,
        score=score,
        severity=Severity.INFO,
    )


def test_aggregate_category_weighted_average() -> None:
    checks: dict[str, BaseCheck] = {
        "a": _FakeCheck("a", Category.SECURITY, weight=0.5),
        "b": _FakeCheck("b", Category.SECURITY, weight=0.5),
    }
    results = [_result("a", 100), _result("b", 80)]
    assert aggregate_category(Category.SECURITY, results, checks) == 90


def test_aggregate_category_unequal_weights() -> None:
    checks: dict[str, BaseCheck] = {
        "a": _FakeCheck("a", Category.SECURITY, weight=0.75),
        "b": _FakeCheck("b", Category.SECURITY, weight=0.25),
    }
    results = [_result("a", 100), _result("b", 0)]
    assert aggregate_category(Category.SECURITY, results, checks) == 75


def test_aggregate_category_returns_none_when_empty() -> None:
    checks: dict[str, BaseCheck] = {"a": _FakeCheck("a", Category.SECURITY, weight=1.0)}
    assert aggregate_category(Category.PERFORMANCE, [_result("a", 100)], checks) is None


def test_critical_failure_caps_category_at_70() -> None:
    checks: dict[str, BaseCheck] = {
        "cert": _FakeCheck(
            "cert", Category.SECURITY, weight=0.1, severity_when_failed=Severity.CRITICAL
        ),
        "headers": _FakeCheck("headers", Category.SECURITY, weight=0.9),
    }
    results = [
        _result("cert", 0, status=Status.FAIL),
        _result("headers", 100),
    ]
    # Without the cap, weighted score would be 0.1 * 0 + 0.9 * 100 = 90.
    # Critical-severity FAIL caps at 70.
    assert aggregate_category(Category.SECURITY, results, checks) == 70


def test_aggregate_overall_excludes_empty_categories() -> None:
    # Only security ran. Overall should equal the security score, not be
    # diluted by the (absent) other categories.
    overall = aggregate_overall({Category.SECURITY: 85})
    assert overall == 85


def test_aggregate_overall_weighted_across_categories() -> None:
    # security 0.40, performance 0.30 — only these ran.
    # weighted = (0.40 * 100 + 0.30 * 60) / 0.70 = 58/0.70 ≈ 82.857 → 83
    overall = aggregate_overall({Category.SECURITY: 100, Category.PERFORMANCE: 60})
    assert overall == 83


def test_compute_scores_skips_categories_with_no_checks() -> None:
    fake = _FakeCheck("a", Category.SECURITY, weight=1.0)
    with patch("app.scoring.aggregator.all_checks", return_value=[fake]):
        overall, by_cat = compute_scores([_result("a", 90)])
    assert overall == 90
    assert by_cat == {"security": 90}
    assert "performance" not in by_cat


def test_errored_check_is_excluded_from_scoring() -> None:
    """A check in ERROR status means 'we couldn't determine' — must not be
    counted as 0 (which would tank the category). It's excluded entirely."""
    checks: dict[str, BaseCheck] = {
        "a": _FakeCheck("a", Category.SECURITY, weight=0.5),
        "b": _FakeCheck("b", Category.SECURITY, weight=0.5),
    }
    results = [_result("a", 100), _result("b", 0, status=Status.ERROR)]
    # Without the exclusion: weighted = 0.5*100 + 0.5*0 = 50 (wrongly tanks).
    # With the exclusion: only `a` counts → 100.
    assert aggregate_category(Category.SECURITY, results, checks) == 100


def test_category_with_only_errored_check_returns_none() -> None:
    """If every check in a category errored, the category is excluded from
    the overall — otherwise a single broken probe (Lighthouse subprocess
    crash) silently grades the whole site as worse than it is."""
    checks: dict[str, BaseCheck] = {
        "lh": _FakeCheck("lh", Category.PERFORMANCE, weight=1.0)
    }
    results = [_result("lh", 0, status=Status.ERROR)]
    assert aggregate_category(Category.PERFORMANCE, results, checks) is None


def test_compute_scores_excludes_errored_only_categories_from_overall() -> None:
    sec = _FakeCheck("sec", Category.SECURITY, weight=1.0)
    lh = _FakeCheck("lh", Category.PERFORMANCE, weight=1.0)
    with patch("app.scoring.aggregator.all_checks", return_value=[sec, lh]):
        overall, by_cat = compute_scores(
            [_result("sec", 90), _result("lh", 0, status=Status.ERROR)]
        )
    # Performance is excluded entirely → overall = security score.
    assert overall == 90
    assert by_cat == {"security": 90}
