"""Check executor.

`run_check` wraps a single check with a hard timeout and converts any
unexpected exception into a `Status.ERROR` result. Checks themselves should
catch their own expected errors and return graceful FAIL/WARN results — this
wrapper is the safety net for the unexpected.
"""

import asyncio
import logging

from app.checks.base import BaseCheck, CheckResult, ScanTarget, Severity, Status

logger = logging.getLogger(__name__)


async def run_check(check: BaseCheck, target: ScanTarget) -> CheckResult:
    try:
        return await asyncio.wait_for(check.run(target), timeout=check.timeout_seconds)
    except asyncio.TimeoutError:
        return CheckResult(
            check_id=check.id,
            status=Status.ERROR,
            score=0,
            severity=check.severity_when_failed,
            observed_value=f"timeout after {check.timeout_seconds}s",
            raw_data={"error": "timeout", "timeout_seconds": check.timeout_seconds},
        )
    except Exception as e:
        logger.exception("check %s raised unexpectedly", check.id)
        return CheckResult(
            check_id=check.id,
            status=Status.ERROR,
            score=0,
            severity=Severity.LOW,
            observed_value=str(e),
            raw_data={"error_type": type(e).__name__, "error": str(e)},
        )
