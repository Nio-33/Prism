"""security.cookies — Set-Cookie flag hygiene."""

from typing import Any

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class CookiesCheck(BaseCheck):
    id = "security.cookies"
    category = Category.SECURITY
    name = "Cookie security flags"
    description = "Verifies every Set-Cookie has Secure, HttpOnly, and SameSite."
    severity_when_failed = Severity.MEDIUM
    weight = 0.05
    timeout_seconds = 10

    async def run(self, target: ScanTarget) -> CheckResult:
        page = await target.fetch_page()
        if page.error:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value=page.error,
            )

        cookies = page.set_cookie_lines
        if not cookies:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="no cookies set",
                expected_value="Secure + HttpOnly + SameSite on every cookie",
                raw_data={"cookie_count": 0},
            )

        analyses = [analyze_cookie(c) for c in cookies]
        problems = [a for a in analyses if a["issues"]]

        if not problems:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value=f"{len(cookies)} cookies, all flagged correctly",
                expected_value="Secure + HttpOnly + SameSite on every cookie",
                raw_data={"cookies": analyses},
            )

        # -10 per cookie with at least one issue, floor at 0.
        score = max(0, 100 - 10 * len(problems))
        status = Status.FAIL if score < 60 else Status.WARN
        return CheckResult(
            check_id=self.id,
            status=status,
            score=score,
            severity=self.severity_when_failed,
            observed_value=f"{len(problems)} of {len(cookies)} cookies missing flags",
            expected_value="Secure + HttpOnly + SameSite on every cookie",
            raw_data={"cookies": analyses, "problem_count": len(problems)},
            remediation_id=f"{self.id}.missing-flags",
        )


def analyze_cookie(set_cookie_line: str) -> dict[str, Any]:
    parts = [p.strip() for p in set_cookie_line.split(";") if p.strip()]
    name = parts[0].split("=", 1)[0] if parts else ""

    flags: set[str] = set()
    samesite = ""
    for p in parts[1:]:
        if "=" in p:
            k, _, v = p.partition("=")
            if k.strip().lower() == "samesite":
                samesite = v.strip().lower()
        else:
            flags.add(p.lower())

    issues: list[str] = []
    if "secure" not in flags:
        issues.append("missing Secure")
    if "httponly" not in flags:
        issues.append("missing HttpOnly")
    if not samesite:
        issues.append("missing SameSite")
    elif samesite not in {"lax", "strict", "none"}:
        issues.append(f"invalid SameSite={samesite}")
    elif samesite == "none" and "secure" not in flags:
        issues.append("SameSite=None requires Secure")

    return {
        "name": name,
        "secure": "secure" in flags,
        "http_only": "httponly" in flags,
        "samesite": samesite or None,
        "issues": issues,
    }


register(CookiesCheck())
