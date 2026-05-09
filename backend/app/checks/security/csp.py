"""security.csp — Content-Security-Policy strictness."""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class CSPCheck(BaseCheck):
    id = "security.csp"
    category = Category.SECURITY
    name = "Content-Security-Policy"
    description = (
        "Verifies a Content-Security-Policy is set and avoids 'unsafe-inline' "
        "and 'unsafe-eval' directives."
    )
    severity_when_failed = Severity.HIGH
    weight = 0.10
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
                raw_data={"error": page.error},
            )

        csp = page.header("content-security-policy")
        if not csp:
            csp_ro = page.header("content-security-policy-report-only")
            if csp_ro:
                return CheckResult(
                    check_id=self.id,
                    status=Status.WARN,
                    score=40,
                    severity=Severity.MEDIUM,
                    observed_value="report-only mode, not enforced",
                    expected_value="enforced CSP without unsafe directives",
                    raw_data={"header": csp_ro, "report_only": True},
                    remediation_id=f"{self.id}.report-only",
                )
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.HIGH,
                observed_value="header absent",
                expected_value="strict CSP",
                remediation_id=f"{self.id}.missing",
            )

        analysis = analyze_csp(csp)
        raw = {"header": csp, **analysis}

        if analysis["unsafe_inline"] and analysis["unsafe_eval"]:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=30,
                severity=Severity.HIGH,
                observed_value="contains unsafe-inline and unsafe-eval",
                expected_value="no unsafe-* directives",
                raw_data=raw,
                remediation_id=f"{self.id}.both-unsafe",
            )
        if analysis["unsafe_inline"]:
            score = 60 if (analysis["has_nonce"] or analysis["has_hash"]) else 50
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=score,
                severity=Severity.MEDIUM,
                observed_value="contains unsafe-inline",
                expected_value="nonce or hash instead of unsafe-inline",
                raw_data=raw,
                remediation_id=f"{self.id}.unsafe-inline",
            )
        if analysis["unsafe_eval"]:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=70,
                severity=Severity.MEDIUM,
                observed_value="contains unsafe-eval",
                expected_value="no unsafe-* directives",
                raw_data=raw,
                remediation_id=f"{self.id}.unsafe-eval",
            )

        score = 100 if (analysis["has_nonce"] or analysis["has_hash"]) else 90
        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=score,
            severity=Severity.INFO,
            observed_value=(
                "strict CSP with nonces/hashes"
                if (analysis["has_nonce"] or analysis["has_hash"])
                else "strict CSP"
            ),
            expected_value="strict CSP",
            raw_data=raw,
        )


def analyze_csp(csp: str) -> dict:
    lower = csp.lower()
    return {
        "unsafe_inline": "'unsafe-inline'" in lower,
        "unsafe_eval": "'unsafe-eval'" in lower,
        "has_nonce": "'nonce-" in lower,
        "has_hash": any(h in lower for h in ("'sha256-", "'sha384-", "'sha512-")),
        "has_default_src": "default-src" in lower,
        "has_script_src": "script-src" in lower,
    }


register(CSPCheck())
