# Prism architecture

A short tour of how the pieces fit together. Pair with PRISM_PRD.md (product requirements) and PRISM_README.md (repo layout).

## Process topology

Five long-running services in `infra/docker-compose.yml`:

| Service       | Image                          | Role                                                                |
|---------------|--------------------------------|---------------------------------------------------------------------|
| `postgres`    | postgres:16-alpine             | Single source of truth for domains, scans, check_results.            |
| `redis`       | redis:7-alpine (AOF on)        | RQ queue + pub/sub for SSE + sliding-window rate limiter.            |
| `api`         | `backend/Dockerfile`           | FastAPI app. Serves all HTTP endpoints. Runs migrations on startup.  |
| `worker`      | `backend/Dockerfile`           | RQ worker on the `default` queue. Runs the `scan_worker`.            |
| `lighthouse`  | `backend/Dockerfile.lighthouse`| RQ worker on the `lighthouse` queue. Runs Lighthouse subprocesses.   |
| `scheduler`   | `backend/Dockerfile`           | Self-host only. Polls `prism.config.yaml`, enqueues scheduled scans. |
| `web`         | `frontend/Dockerfile`          | Next.js 15 app. Proxies `/api/*` to the FastAPI service.             |

The frontend can be deployed separately (Vercel) — set `NEXT_PUBLIC_API_BASE_URL` to the API hostname and the proxy rewrites in `next.config.js` will hit the right place.

## Request flow: a scan

1. **Trigger.** `POST /api/scans` (browser, GitHub Action, or webhook). The IP rate limiter checks Redis. A `scans` row is created with `status=queued`. An RQ job is enqueued on the `default` queue. The response returns immediately with a `scan_id`.

2. **Worker pickup.** A `worker` container picks up the `execute_scan` job. It:
   - Loads the `Scan` row, marks it `running`.
   - Calls `discover()` to ensure all `BaseCheck` subclasses are registered.
   - Splits checks into **inline** (run via `asyncio.gather`) and **dispatched** (sent to the `lighthouse` queue).

3. **Inline checks.** Each runs concurrently. On completion, the worker writes a `check_results` row and publishes a `check_complete` event to the Redis channel `scan:<scan_id>`.

4. **Dispatched checks.** The Lighthouse RQ job runs in the `lighthouse` container, which has Chromium installed. It writes its own `check_results` row + publishes its own SSE event. The scan worker polls Postgres until the row exists (or times out).

5. **Live streaming.** The browser's `EventSource` connection to `/api/scans/{id}/stream` is held open by the API. On connect:
   - Subscribe to the Redis channel **first** (so messages during the next step are buffered).
   - Replay every `check_results` row with `seq > Last-Event-ID` (catch-up).
   - Forward live events from Redis until `scan_complete` arrives, then close.

6. **Aggregation.** Once all results are in, the worker computes the weighted category scores and overall, applies the critical-severity-cap-at-70 rule, computes the letter grade. It writes the final aggregate to the `scans` row and denormalizes the latest values onto the `domains` row (for fast badge + dashboard reads).

7. **Alerts.** Self-host only. The worker iterates `prism.config.yaml` destinations for the domain and fires Slack/Discord/email/webhook alerts for relevant events.

## SSE design

Why SSE and not WebSockets: the data flow is one-way (server → browser), HTTP-native, works through any reverse proxy without `Upgrade` config, and `EventSource` provides auto-reconnect with `Last-Event-ID`. WebSockets would give us a bidirectional channel we never use.

Catch-up correctness: `subscribe → query → replay → forward` is the order. Reversing `subscribe` and `query` introduces a race where events published between the two are lost.

`seq` is a `BIGINT IDENTITY` on `check_results`. It's unique across all scans (not per-scan), which is fine because the SSE subscription is scoped to one scan, and dedup is by `seq` (a scalar).

## Check engine

Every check subclasses `BaseCheck` (`app/checks/base.py`) and implements `run(target) -> CheckResult`. Class attributes (`id`, `category`, `severity_when_failed`, `weight`, `timeout_seconds`, `dispatch_queue`) are the metadata.

`ScanTarget.fetch_page()` does a single HTTP GET behind an `asyncio.Lock` so 8 header-related checks running in parallel make 1 request, not 8.

`dispatch_queue` controls execution mode:
- `None` (default): runner awaits `run()` inline.
- `"lighthouse"`: enqueued to the `lighthouse` RQ queue; the dedicated worker handles it and the scan worker polls for the row.

`registry.discover()` walks `app.checks.*` and imports each module, triggering side-effect `register(SomeCheck())` calls at module bottom. Idempotent.

## Scoring

Weighted average within a category, weighted sum across categories.

- Category weights: security 0.40, performance 0.30, infrastructure 0.15, hygiene 0.15. Set in `app/scoring/weights.py`.
- Critical-severity FAIL or ERROR caps the category score at 70. From PRD: "a missing TLS cert cannot be averaged away by perfect headers."
- Categories with zero checks are excluded from the overall (so a v1 scan that lacks a category doesn't get inflated).

Letter grade thresholds are in `app/scoring/grader.py` and are part of the public contract.

## Data model

```
domains          1 ───< scans          1 ───< check_results
   (PK: domain)         (PK: scan_id)         (PK: check_result_id)
                                              seq BIGINT IDENTITY UNIQUE
```

`scans.domain` is FK to `domains`. `check_results.scan_id` is FK to `scans` with `ON DELETE CASCADE`.

Indexes:
- `scans (domain, triggered_at DESC)` — drives history-graph queries.
- `check_results (scan_id)` — single-scan reads.
- `check_results (scan_id, seq)` — SSE catch-up replay.

`domains.latest_*` columns are denormalized (badge endpoint reads them on every request — must be cheap).

## What's deferred

- **Multi-region probes** (the v2 wedge): scan from Lagos, Nairobi, Cape Town, US-East, EU-West.
- **Real-user-monitoring (RUM)** ingestion.
- **Lighthouse on managed service** (Browserless): only if the Hetzner box can't sustain throughput.
- **eTLD+1 extraction** for the DNS check (so SPF/DMARC lookups work on subdomain inputs).
