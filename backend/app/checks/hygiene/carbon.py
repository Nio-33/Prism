"""hygiene.carbon — per-page-load CO2 estimate.

Rough estimate based on the websitecarbon.com formula:
  KWh = bytes * 0.81 / 1e9                (energy per GB transferred)
  CO2 grams = KWh * 442                   (global grid carbon intensity)

This v1 implementation only counts the HTML body — a real measurement
would include JS, CSS, images, fonts. We document the limitation in the
description so users don't over-trust the number.
"""

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

KWH_PER_BYTE = 0.81 / 1_000_000_000
CO2_GRAMS_PER_KWH = 442


class CarbonCheck(BaseCheck):
    id = "hygiene.carbon"
    category = Category.HYGIENE
    name = "Carbon Footprint"
    description = (
        "Estimates per-page CO2 emissions from HTML weight. v1 measures only "
        "the HTML body; full asset transfer is a v1.5 polish."
    )
    severity_when_failed = Severity.LOW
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
            )

        body = page.body or ""
        bytes_size = len(body.encode("utf-8"))
        kwh = bytes_size * KWH_PER_BYTE
        co2_grams = kwh * CO2_GRAMS_PER_KWH

        # Bands from websitecarbon.com's "what's a good page weight" guidance.
        if co2_grams < 0.5:
            status, score = Status.PASS, 100
        elif co2_grams < 1.0:
            status, score = Status.PASS, 90
        elif co2_grams < 2.0:
            status, score = Status.PASS, 75
        elif co2_grams < 5.0:
            status, score = Status.WARN, 60
        else:
            status, score = Status.WARN, 40

        return CheckResult(
            check_id=self.id,
            status=status,
            score=score,
            severity=Severity.LOW,
            observed_value=f"{co2_grams:.2f} g CO2 per visit (HTML only)",
            expected_value="< 0.5 g per visit",
            raw_data={
                "html_bytes": bytes_size,
                "co2_grams_per_load": round(co2_grams, 4),
                "kwh_per_load": round(kwh, 6),
                "method": "websitecarbon.com formula, HTML body only",
            },
        )


register(CarbonCheck())
