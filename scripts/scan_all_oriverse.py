"""Internal dogfood scanner.

Triggers a Prism scan against every Oriverse property, polls until done,
writes a CSV summary, and (optionally) posts a Slack message.

Run from the repo root:

    python scripts/scan_all_oriverse.py \\
        --endpoint http://localhost:8000 \\
        --output /tmp/oriverse-scans.csv

Or against the canonical hosted instance (rate-limited, may take a while):

    python scripts/scan_all_oriverse.py \\
        --endpoint https://prism.oriverse.world

Pre-launch goal: every property scores A or A+. Properties that score below A
are the launch-week fix list.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import os
import sys
from dataclasses import dataclass

import httpx

ORIVERSE_PROPERTIES = [
    "auris.oriverse.world",
    "qore.oriverse.world",
    "deyhearme.com",
    "pathora.cc",
    "lyriclab.app",
    "casacomfort.com.ng",
    "alkebu-lan.oriverse.world",
    "geo.oriverse.world",
    "forge.oriverse.world",
    "itan.oriverse.world",
    "pulpit.oriverse.world",
    "visioneer.oriverse.world",
    "postsync.oriverse.world",
    "oriverse.world",
    # The classified sixth-division property and Nio's portfolio are added
    # via --extra at scan time.
]


@dataclass
class ScanOutcome:
    domain: str
    scan_id: str | None
    status: str
    overall_score: int | None
    grade: str | None
    error: str | None = None


async def trigger(client: httpx.AsyncClient, endpoint: str, domain: str) -> str | None:
    try:
        resp = await client.post(
            f"{endpoint}/api/scans",
            json={"domain": domain},
            timeout=15.0,
        )
        if resp.status_code == 429:
            print(f"  {domain}: rate-limited, waiting 60s and retrying once", file=sys.stderr)
            await asyncio.sleep(60)
            resp = await client.post(
                f"{endpoint}/api/scans", json={"domain": domain}, timeout=15.0
            )
        resp.raise_for_status()
        return resp.json().get("scan_id")
    except httpx.HTTPError as e:
        print(f"  {domain}: trigger failed: {e}", file=sys.stderr)
        return None


async def poll(
    client: httpx.AsyncClient, endpoint: str, scan_id: str, timeout_seconds: float
) -> dict | None:
    deadline = asyncio.get_event_loop().time() + timeout_seconds
    while asyncio.get_event_loop().time() < deadline:
        await asyncio.sleep(5.0)
        try:
            resp = await client.get(f"{endpoint}/api/scans/{scan_id}", timeout=10.0)
            resp.raise_for_status()
            data = resp.json()
            if data["status"] in {"completed", "failed", "timeout"}:
                return data
        except httpx.HTTPError:
            continue
    return None


async def scan_one(
    client: httpx.AsyncClient, endpoint: str, domain: str, timeout: float
) -> ScanOutcome:
    print(f"→ {domain}")
    scan_id = await trigger(client, endpoint, domain)
    if scan_id is None:
        return ScanOutcome(domain, None, "trigger_failed", None, None, "trigger failed")
    result = await poll(client, endpoint, scan_id, timeout)
    if result is None:
        return ScanOutcome(domain, scan_id, "timeout", None, None, "polling timed out")
    return ScanOutcome(
        domain=domain,
        scan_id=scan_id,
        status=result["status"],
        overall_score=result.get("overall_score"),
        grade=result.get("grade"),
    )


async def slack_summary(webhook_url: str, outcomes: list[ScanOutcome]) -> None:
    completed = [o for o in outcomes if o.grade]
    failed = [o for o in outcomes if not o.grade]
    below_a = [o for o in completed if not o.grade.startswith("A")]

    text = (
        f"*Prism dogfood scan*: {len(completed)}/{len(outcomes)} completed\n"
    )
    if below_a:
        text += "\n*Below A (launch-week fix list):*\n"
        for o in sorted(below_a, key=lambda x: x.overall_score or 0):
            text += f"  • {o.domain} — {o.grade} ({o.overall_score})\n"
    if failed:
        text += "\n*Failed to scan:*\n"
        for o in failed:
            text += f"  • {o.domain} — {o.error or o.status}\n"
    if not below_a and not failed:
        text += "\n:tada: every property is A or A+."

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            await client.post(webhook_url, json={"text": text})
        except httpx.HTTPError as e:
            print(f"slack post failed: {e}", file=sys.stderr)


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default="http://localhost:8000")
    parser.add_argument("--output", default="oriverse-scans.csv")
    parser.add_argument("--extra", nargs="*", default=[],
                        help="Additional domains to include")
    parser.add_argument("--timeout", type=float, default=180.0,
                        help="Per-scan timeout in seconds")
    parser.add_argument("--concurrency", type=int, default=2,
                        help="Concurrent scans (keep low to avoid rate limits)")
    args = parser.parse_args()

    domains = ORIVERSE_PROPERTIES + list(args.extra)
    print(f"Scanning {len(domains)} domain(s) against {args.endpoint}")

    sem = asyncio.Semaphore(args.concurrency)

    async def _bounded(client: httpx.AsyncClient, d: str) -> ScanOutcome:
        async with sem:
            return await scan_one(client, args.endpoint, d, args.timeout)

    async with httpx.AsyncClient() as client:
        outcomes = await asyncio.gather(*(_bounded(client, d) for d in domains))

    # Write CSV.
    with open(args.output, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["domain", "status", "grade", "overall_score", "scan_id", "error"])
        for o in sorted(outcomes, key=lambda x: x.overall_score or 0):
            w.writerow([o.domain, o.status, o.grade or "", o.overall_score or "",
                        o.scan_id or "", o.error or ""])
    print(f"\nWrote {args.output}")

    # Print summary.
    completed = [o for o in outcomes if o.grade]
    below_a = [o for o in completed if not (o.grade or "").startswith("A")]
    print(f"\n{len(completed)}/{len(outcomes)} completed; {len(below_a)} below A")
    for o in sorted(below_a, key=lambda x: x.overall_score or 0):
        print(f"  {o.domain}: {o.grade} ({o.overall_score})")

    slack = os.environ.get("SLACK_WEBHOOK_URL")
    if slack:
        await slack_summary(slack, outcomes)
        print("Slack summary posted.")

    return 0 if not below_a else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
