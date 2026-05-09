"""security.ports — TCP probe of ports that should not be exposed.

Conservative scope: probe a small fixed set of "definitely shouldn't be
publicly reachable" ports (databases, FTP, Telnet). We do NOT scan random or
service-discovery port ranges — that would be both abusive and slow. Each
probe has a 2-second TCP-connect timeout.
"""

import asyncio
import contextlib

from app.checks.base import BaseCheck, Category, CheckResult, ScanTarget, Severity, Status
from app.checks.registry import register

# Map of port → (service name, severity-if-open).
# Critical = data store directly exposed to the internet — full game over.
# High = legacy plaintext protocol that should not be open.
RISKY_PORTS: dict[int, tuple[str, Severity]] = {
    21: ("ftp", Severity.HIGH),
    23: ("telnet", Severity.HIGH),
    3306: ("mysql", Severity.CRITICAL),
    5432: ("postgres", Severity.CRITICAL),
    6379: ("redis", Severity.CRITICAL),
    9200: ("elasticsearch", Severity.CRITICAL),
    27017: ("mongodb", Severity.CRITICAL),
}

PROBE_TIMEOUT_SECONDS = 2.0


class PortsCheck(BaseCheck):
    id = "security.ports"
    category = Category.SECURITY
    name = "Exposed ports"
    description = (
        "Probes a small set of ports that should not be exposed (databases, "
        "FTP, Telnet) and reports any that accept TCP connections."
    )
    severity_when_failed = Severity.HIGH
    weight = 0.06
    timeout_seconds = 20

    async def run(self, target: ScanTarget) -> CheckResult:
        host = target.hostname
        if not host:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value="no hostname",
            )

        # Pre-resolve once — without this, every port probe attempts its own
        # DNS lookup. If the host doesn't resolve, every probe returns False
        # and the check incorrectly reports "no risky ports open" (PASS) for
        # what's really an unreachable host.
        import socket as _socket
        try:
            await asyncio.get_event_loop().run_in_executor(
                None, _socket.gethostbyname, host
            )
        except _socket.gaierror as e:
            return CheckResult(
                check_id=self.id,
                status=Status.ERROR,
                score=0,
                severity=Severity.LOW,
                observed_value=f"DNS resolution failed: {e}",
                raw_data={"error": str(e)},
            )

        ports = list(RISKY_PORTS.keys())
        results = await asyncio.gather(*(_probe(host, p) for p in ports))

        open_ports = [
            {"port": p, "service": RISKY_PORTS[p][0], "severity": RISKY_PORTS[p][1].value}
            for p, is_open in zip(ports, results, strict=True)
            if is_open
        ]

        if not open_ports:
            return CheckResult(
                check_id=self.id,
                status=Status.PASS,
                score=100,
                severity=Severity.INFO,
                observed_value=f"none of {len(ports)} risky ports open",
                expected_value="risky ports not publicly reachable",
                raw_data={"probed": ports, "open": []},
            )

        has_critical = any(op["severity"] == Severity.CRITICAL.value for op in open_ports)
        score = 0 if has_critical else max(20, 100 - 30 * len(open_ports))
        return CheckResult(
            check_id=self.id,
            status=Status.FAIL,
            score=score,
            severity=Severity.CRITICAL if has_critical else Severity.HIGH,
            observed_value=", ".join(f"{op['port']} ({op['service']})" for op in open_ports),
            expected_value="risky ports closed or firewalled",
            raw_data={"probed": ports, "open": open_ports},
            remediation_id=f"{self.id}.exposed",
        )


async def _probe(host: str, port: int) -> bool:
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=PROBE_TIMEOUT_SECONDS,
        )
    except (asyncio.TimeoutError, OSError):
        return False
    writer.close()
    with contextlib.suppress(Exception):
        await writer.wait_closed()
    return True


register(PortsCheck())
