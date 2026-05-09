"""security.cors — Access-Control-Allow-Origin misconfiguration.

The dangerous case is `Access-Control-Allow-Origin: *` combined with
`Access-Control-Allow-Credentials: true`. Browsers will refuse this combination,
but a misconfigured server reflecting Origin without restriction is the more
common real-world bug — that is detectable from a single GET via the headers.
"""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register


class CORSCheck(BaseCheck):
    id = "security.cors"
    category = Category.SECURITY
    name = "CORS configuration"
    description = (
        "Detects permissive CORS misconfigurations — wildcard origins combined "
        "with credentials."
    )
    severity_when_failed = Severity.HIGH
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

        acao = page.header("access-control-allow-origin")
        acac = page.header("access-control-allow-credentials")

        if not acao:
            # No CORS = same-origin only = safe by default.
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value="no CORS headers (same-origin only)",
                expected_value="no wildcard with credentials",
                raw_data={"acao": None, "acac": None},
            )

        is_wildcard = acao.strip() == "*"
        allows_credentials = bool(acac and acac.strip().lower() == "true")
        raw = {"acao": acao, "acac": acac}

        if is_wildcard and allows_credentials:
            return CheckResult(
                check_id=self.id,
                status=Status.FAIL,
                score=0,
                severity=Severity.CRITICAL,
                observed_value="ACAO=* with ACAC=true",
                expected_value="specific origin OR no credentials with wildcard",
                raw_data=raw,
                remediation_id=f"{self.id}.wildcard-credentials",
            )
        if is_wildcard:
            return CheckResult(
                check_id=self.id,
                status=Status.WARN,
                score=70,
                severity=Severity.LOW,
                observed_value="ACAO=*",
                expected_value="specific origin",
                raw_data=raw,
                remediation_id=f"{self.id}.wildcard",
            )
        return CheckResult(
            check_id=self.id,
            status=Status.PASS,
            score=100,
            severity=Severity.INFO,
            observed_value=f"ACAO={acao}",
            expected_value="specific origin",
            raw_data=raw,
        )


register(CORSCheck())
