# Prism

> Refract every URL into its full spectrum. Open-source, self-hostable continuous web posture monitoring for security, performance, SEO, and infrastructure — with a fix-it-now workflow, public score badges, and a GitHub Action that blocks bad deploys. No signup, no API key, no auth.

**An Oriverse Systems product. MIT-licensed. v1.1 — open-source pivot.**

---

## What this is

Prism scans any URL, runs 25+ checks across security, performance, SEO, accessibility, and infrastructure, returns a weighted A+ to F letter grade, and ships every failed check with a copy-pasteable remediation. Scans run on demand, on schedule (self-host), on every git push (via a GitHub Action), and on every deploy (via webhook). Score history is retained per domain so teams can prove their posture is improving over time.

Web-Check shows you data. Prism scores you, tells you what to fix in priority order, and verifies the fix the next time you scan. Detectify costs $200+/month — Prism is free and self-hostable on any 4GB VPS. SecurityHeaders.com only does headers. Lighthouse CI only does performance. Prism unifies all of it into one tool, one grade, one history graph, one remediation library — with no signup, no API key, no auth.

Two ways to use Prism:

- **Hosted:** [`prism.oriverse.world`](https://prism.oriverse.world) — Oriverse runs the canonical instance as a free public utility. Paste a URL, get a scan. Rate-limited by IP (60 scans/hour default).
- **Self-hosted:** clone this repo, edit `prism.config.yaml`, run `docker compose up -d`. Full stack on your own box, behind your own firewall, with no data leaving your network.

## Status

Pre-build. PRD locked at v1.1. Six-week MVP target. Internal dogfooding planned across all 16 Oriverse properties (Auris, Qore, DeyHearMe, Pathora, LyricLab, CasaComfort, Alkebu-lan, Oriverse Geo, Forge, ÌTÀN, PULPIT, Visioneer, PostSync, Oriverse.world, plus the classified sixth-division property and the Nio personal portfolio) before public launch.

## Tech stack

- **Backend:** FastAPI (Python 3.11+)
- **Worker queue:** RQ on Redis 7
- **Database:** Postgres 16 (Alembic migrations, runs as a service in `docker-compose.yml`)
- **Frontend:** Next.js 15 (App Router), Tailwind CSS, GSAP
- **Real-time scan streaming:** Server-Sent Events (SSE) from FastAPI, fed by Redis pub/sub
- **Lighthouse:** Headless Chromium in dedicated worker container (`prism-lighthouse`)
- **TLS/DNS analysis:** Python `ssl`, `cryptography`, `dnspython`, raw sockets
- **Tech stack fingerprinting:** Wappalyzer-compatible ruleset, server-side
- **Email (optional):** Resend
- **Auth:** none — no users, no accounts, no API keys, no Firebase
- **Hosted deployment:** Hetzner CPX22 via Coolify (`157.180.26.254`), Next.js frontend on Vercel
- **Self-host:** any Docker-capable host with 4GB+ RAM
- **Domain:** `prism.oriverse.world` (canonical hosted instance), `prism.dev` reserved (standalone brand)
- **Observability:** Sentry (optional), `/metrics` Prometheus endpoint

## Repo layout

```
prism/
├── backend/
│   ├── app/
│   │   ├── api/                  # FastAPI routes
│   │   │   ├── scans.py
│   │   │   ├── domains.py
│   │   │   ├── webhooks.py       # Vercel/Netlify/GitHub deploy hooks
│   │   │   ├── badges.py         # SVG badge endpoint
│   │   │   ├── stream.py         # SSE endpoint for live scan results
│   │   │   └── metrics.py        # Prometheus-compatible metrics
│   │   ├── checks/               # The check engine
│   │   │   ├── base.py           # BaseCheck class, result schema
│   │   │   ├── registry.py       # Check registration and discovery
│   │   │   ├── runner.py         # Parallel execution orchestration
│   │   │   ├── security/
│   │   │   │   ├── tls.py
│   │   │   │   ├── cert.py
│   │   │   │   ├── hsts.py
│   │   │   │   ├── csp.py
│   │   │   │   ├── frame_options.py
│   │   │   │   ├── content_type_options.py
│   │   │   │   ├── referrer_policy.py
│   │   │   │   ├── permissions_policy.py
│   │   │   │   ├── cookies.py
│   │   │   │   ├── cors.py
│   │   │   │   ├── ports.py
│   │   │   │   └── dns.py        # SPF, DKIM, DMARC, DNSSEC, CAA
│   │   │   ├── performance/
│   │   │   │   └── lighthouse.py # All four Lighthouse scores + CWV
│   │   │   ├── infrastructure/
│   │   │   │   ├── redirects.py
│   │   │   │   ├── mixed_content.py
│   │   │   │   ├── tech_stack.py
│   │   │   │   ├── cdn.py
│   │   │   │   └── server_location.py
│   │   │   └── hygiene/
│   │   │       ├── trackers.py
│   │   │       ├── sri.py
│   │   │       ├── og_assets.py
│   │   │       └── robots_sitemap.py
│   │   ├── scoring/
│   │   │   ├── weights.py        # Category weights, severity multipliers
│   │   │   ├── grader.py         # Score → A+/A/A-/B+/.../F
│   │   │   └── aggregator.py     # Roll up category scores to overall
│   │   ├── workers/
│   │   │   ├── scan_worker.py    # Parent scan job, fan-out logic
│   │   │   ├── check_worker.py   # Individual check execution
│   │   │   ├── lighthouse_worker.py
│   │   │   ├── alerts_worker.py  # Score-drop and cert-expiry alerts (self-host)
│   │   │   └── scheduler.py      # Cron-like scheduler for monitored_domains
│   │   ├── db/
│   │   │   ├── connection.py     # Postgres connection pool
│   │   │   ├── models.py         # SQLAlchemy models
│   │   │   └── queries.py        # Hand-rolled queries for hot paths
│   │   ├── streaming/
│   │   │   └── pubsub.py         # Redis pub/sub helpers for SSE
│   │   ├── ratelimit/
│   │   │   └── middleware.py     # IP-based sliding-window limiter
│   │   ├── integrations/
│   │   │   ├── resend.py
│   │   │   ├── slack.py
│   │   │   └── discord.py
│   │   ├── remediations/
│   │   │   └── library/          # Markdown remediation cards (read at request time)
│   │   │       ├── tls/
│   │   │       ├── hsts/
│   │   │       ├── csp/
│   │   │       └── ...           # 50+ cards at v1
│   │   ├── config.py             # Env + prism.config.yaml loader
│   │   └── main.py               # FastAPI app entrypoint
│   ├── migrations/               # Alembic migrations
│   ├── tests/
│   ├── Dockerfile
│   ├── Dockerfile.lighthouse     # Separate image for Chromium workers
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   ├── app/                      # Next.js 15 App Router
│   │   ├── (marketing)/          # Landing (paste-URL hero), pricing-free FAQ, blog
│   │   ├── scan/[scan_id]/       # Public scan-result page (URL-addressable)
│   │   ├── domain/[domain]/      # Per-domain history view
│   │   └── api/                  # Next.js route handlers (proxy to FastAPI)
│   ├── components/
│   │   ├── prism-logo.tsx
│   │   ├── url-scan-input.tsx    # The hero "paste URL" component
│   │   ├── score-grade.tsx       # The big A+/B/F display
│   │   ├── category-breakdown.tsx
│   │   ├── check-list.tsx
│   │   ├── remediation-card.tsx
│   │   ├── history-graph.tsx
│   │   └── refraction-loader.tsx # GSAP prism animation
│   ├── lib/
│   │   ├── api.ts                # FastAPI client
│   │   └── sse.ts                # SSE consumer for live scan updates
│   ├── styles/
│   └── package.json
├── github-action/                # The prism-action repo (separately published)
│   ├── action.yml
│   ├── src/
│   └── README.md
├── infra/
│   ├── coolify/                  # Coolify deploy configs
│   ├── docker-compose.yml        # Self-host stack: api, worker, lighthouse, redis, postgres, web
│   ├── docker-compose.dev.yml    # Local dev overrides
│   └── nginx.conf
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── CHECKS.md                 # Documentation for every check
│   ├── REMEDIATION_AUTHORING.md  # How to write a remediation card
│   └── SELF_HOSTING.md           # End-to-end self-host guide
├── scripts/
│   ├── run_check_locally.py      # CLI runner for testing one check
│   └── scan_all_oriverse.py      # Internal dogfood script
├── prism.config.example.yaml     # Self-host config template
├── .env.example
├── README.md
├── LICENSE                       # MIT
└── CONTRIBUTING.md
```

## Environment variables

```bash
# FastAPI
PRISM_ENV=development|staging|production
PRISM_API_BASE_URL=https://api.prism.oriverse.world
PRISM_FRONTEND_URL=https://prism.oriverse.world

# Postgres
DATABASE_URL=postgresql://prism:prism@postgres:5432/prism

# Redis (queue + pub/sub + rate limiter)
REDIS_URL=redis://redis:6379/0

# Lighthouse worker
CHROMIUM_PATH=/usr/bin/chromium
LIGHTHOUSE_WORKER_CONCURRENCY=2

# Rate limiting (hosted-instance defaults; tune freely on self-host)
PRISM_RATE_LIMIT_PER_HOUR=60          # Per IP
PRISM_DOMAIN_RATE_LIMIT_SECONDS=60    # Min seconds between scans of same domain

# History retention (days; 0 = keep forever)
PRISM_HISTORY_RETENTION_DAYS=365

# Webhook validation (optional shared secret for /api/webhooks/deploy)
PRISM_WEBHOOK_SECRET=

# Email alerts (optional, self-host only)
RESEND_API_KEY=

# Observability (optional)
SENTRY_DSN=
```

No Firebase variables. No Stripe or Paystack variables. No `PRISM_INTERNAL_API_KEY`. They were in the v1.0 PRD and were removed in the OSS pivot.

## The check engine — design contract

Every check inherits from `BaseCheck` and implements a single `run(target: ScanTarget) -> CheckResult` method. The contract is enforced by mypy and tested at registration time.

```python
class BaseCheck:
    id: str                        # e.g. "security.hsts"
    category: str                  # security | performance | infrastructure | hygiene
    name: str                      # Human-readable name
    description: str               # Shown in the dashboard
    severity_when_failed: Severity # critical | high | medium | low | info
    weight: float                  # Within its category, 0.0 to 1.0
    timeout_seconds: int           # Hard timeout

    def run(self, target: ScanTarget) -> CheckResult:
        raise NotImplementedError
```

`CheckResult` is the structured output every check returns. It includes `status` (pass/warn/fail/error), `score` (0-100), `observed_value`, `expected_value`, `raw_data` (JSON for debugging and remediation logic), and `remediation_id`. The aggregator computes the category score as a weighted sum and the grader maps the overall to a letter.

Adding a new check is a three-step process: write the class, register it in `checks/registry.py`, author the remediation card. The runner discovers checks at startup; no other wiring is needed.

## The remediation library — authoring contract

Each remediation card is a Markdown file in `backend/app/remediations/library/<check_id>/<stack>.md`. Cards must include frontmatter with `check_id`, `stack`, `severity`, `last_reviewed`. The body must include four sections: **What's broken**, **Why it matters**, **Fix** (copy-pasteable code/config), **Verify**.

Cards are read directly from disk at request time — there is no seed step into the database. The repo is the source of truth, PRs are the authoring workflow. This makes external contribution friction-free and avoids drift between repo content and DB content.

The v1 stack list per check: Vercel, Netlify, Cloudflare Pages, Nginx, Apache, Caddy, AWS CloudFront. Not every check needs a card for every stack — a TLS protocol check is meaningless on Vercel (which handles TLS for you) but critical on Nginx. The library uses a fallback hierarchy: stack-specific → category-specific → generic.

50 cards ship at v1. Contributing a new card is one of the primary OSS contributor on-ramps.

## Scoring model — exact specification

Each check returns a 0-100 score. Within a category, scores are weighted by the check's `weight` and summed. Categories themselves have weights for the overall: security 0.40, performance 0.30, infrastructure 0.15, hygiene 0.15. The overall is the weighted sum of category scores, capped at 100.

Letter grade mapping:
- 97-100 → A+
- 93-96 → A
- 90-92 → A-
- 87-89 → B+
- 83-86 → B
- 80-82 → B-
- 77-79 → C+
- 73-76 → C
- 70-72 → C-
- 60-69 → D
- below 60 → F

A critical-severity failure caps the category score at 70 regardless of other checks passing. This is intentional — a missing TLS cert cannot be averaged away by perfect headers.

## Scan flow — from request to result

1. User triggers a scan via dashboard, GitHub Action, or webhook.
2. FastAPI applies the IP rate limit (Redis-backed sliding window), creates a `scan` row in Postgres with status `queued`, returns the `scan_id`.
3. A `scan` parent job is enqueued in RQ. The job ID is returned to the caller alongside the `scan_id`.
4. Frontend opens an SSE connection to `/api/scans/{scan_id}/stream` to receive live updates.
5. The scan worker picks up the parent job. It fans out individual check jobs into the worker pool — security/infrastructure/hygiene checks go to the `default` queue, the Lighthouse check goes to the `lighthouse` queue (separate worker pool, separate Docker image).
6. Each check writes its `CheckResult` to the `check_results` table as it completes, then publishes a `scan:{scan_id}:check` message to a Redis pub/sub channel. The SSE endpoint subscribes to that channel and streams results to the browser, which renders them live.
7. When all checks complete (or timeout), the scan worker computes category scores, the overall, and the letter grade. It updates the `scans` row to `completed`, denormalizes the result onto the `domains` row (`latest_*` columns), and publishes a `scan:{scan_id}:done` event.
8. Post-scan handlers fire: alert webhooks for self-hosters with configured destinations (`prism.config.yaml`), badge cache invalidation, score-drop record written for trend tracking.

## Scan triggers

**Manual.** `POST /api/scans` with `{ "domain": "example.com" }`. No auth header needed. Subject to the IP rate limiter on the hosted instance.

**Scheduled.** *Self-hosted only.* The `scheduler.py` worker runs every minute, queries `monitored_domains` for rows whose `next_scan_at` is in the past, enqueues scans, and updates `next_scan_at` based on the configured cron expression. Domains and schedules come from `prism.config.yaml`.

**GitHub Action.** Repo-level integration. The `prism-action` Node.js action calls `POST /api/scans` against either the hosted instance or a configured self-hosted endpoint, polls for completion, and exposes the grade as a GitHub check run. Below-threshold grades fail the workflow.

```yaml
# .github/workflows/prism.yml
- uses: oriverse/prism-action@v1
  with:
    domain: pathora.cc
    min-grade: A-
    # Optional: target a self-hosted instance instead of prism.oriverse.world
    # endpoint: https://prism.example.com
    # secret: ${{ secrets.PRISM_WEBHOOK_SECRET }}
```

**Webhook.** `POST /api/webhooks/deploy` accepts a JSON body `{ "domain": "...", "commit_sha": "...", "secret": "..." }`. If `PRISM_WEBHOOK_SECRET` is configured, the secret is validated; otherwise the webhook is open (default for the hosted instance, IP rate-limited). Designed for Vercel/Netlify post-deploy hooks but stack-agnostic.

## Open API

Open and unauthenticated. Rate-limited by IP. Same endpoints power the dashboard, the GitHub Action, and any third-party integration.

Core endpoints:
- `POST /api/scans` — trigger a scan (returns `scan_id`)
- `GET /api/scans/{scan_id}` — fetch a scan result
- `GET /api/scans/{scan_id}/stream` — SSE stream of live check results
- `GET /api/domains/{domain}/scans` — list scans for a domain (history)
- `GET /api/domains/{domain}` — domain summary (latest score, grade, last scanned)
- `GET /api/remediations/{check_id}/{stack}` — fetch a remediation card
- `GET /api/badge/{domain}.svg?variant=minimal|full` — public score badge
- `POST /api/webhooks/deploy` — deploy webhook
- `GET /metrics` — Prometheus-compatible metrics

OpenAPI spec auto-generated from FastAPI at `/docs`.

## Self-hosting

Prism is built to be self-hosted. The full stack ships in one `docker-compose.yml`.

```bash
# 1. Clone
git clone https://github.com/Oriverse/prism.git
cd prism

# 2. Configure
cp .env.example .env
cp prism.config.example.yaml prism.config.yaml
# Edit prism.config.yaml to list domains, schedules, alert destinations

# 3. Bring up the stack
docker compose -f infra/docker-compose.yml up -d

# 4. Open the dashboard
open http://localhost:3000
```

Recommended host: any 4GB+ VPS with Docker. The Lighthouse container needs `--shm-size=2gb` (already configured in the shipped compose file). The Postgres data volume should be backed up off-box — don't trust a single VPS.

`prism.config.yaml` example:

```yaml
# Domains to monitor on a schedule (self-host only)
monitored_domains:
  - domain: example.com
    schedule: "0 */6 * * *"      # Every 6 hours
    alerts:
      - type: slack
        webhook_url_env: SLACK_WEBHOOK_URL
        on: [score_drop, cert_expiry]
      - type: email
        to: ops@example.com
        on: [grade_drop]

# Global alert defaults
alerts:
  cert_expiry_days: [30, 14, 7, 1]
  score_drop_threshold: 5

# Rate limits (override env defaults)
rate_limits:
  per_ip_per_hour: 0   # 0 = unlimited (typical for self-host)
```

See `docs/SELF_HOSTING.md` for the full guide including Coolify-specific notes.

## Local development

```bash
# 1. Clone
git clone https://github.com/Oriverse/prism.git
cd prism

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env  # Fill in values

# 3. Bring up Postgres + Redis for local dev
docker compose -f ../infra/docker-compose.dev.yml up -d

# 4. Run migrations
alembic upgrade head

# 5. Run the API
uvicorn app.main:app --reload --port 8000

# 6. Worker (separate terminal)
rq worker --url $REDIS_URL default lighthouse

# 7. Frontend (separate terminal)
cd ../frontend
npm install
npm run dev  # http://localhost:3000

# 8. CLI runner (test one check without full scan)
python scripts/run_check_locally.py --check security.hsts --domain pathora.cc
```

## Deployment notes (canonical hosted instance)

The Hetzner CPX22 is the existing Oriverse box at `157.180.26.254`, Coolify-managed. Prism deploys as a Coolify-managed `docker-compose.yml` with these services: `prism-api` (FastAPI), `prism-worker` (general RQ worker), `prism-lighthouse` (Chromium worker pool, isolated container), `prism-postgres` (Postgres 16), and `prism-redis` (Redis 7). The Next.js frontend deploys to Vercel separately and proxies `/api/*` to `api.prism.oriverse.world`.

⚠️ **Known gotchas that bit other Oriverse deploys.**

1. **Port config.** FastAPI must bind `0.0.0.0:8000`. Coolify's reverse proxy expects 8000; binding to 8080 or letting it default to uvicorn 8000-on-localhost will surface as a 502 from the public URL.
2. **Chromium memory.** The Lighthouse worker container needs `--shm-size=2gb` or it OOMs on memory-heavy pages. Set this in the Coolify container config, not in `Dockerfile.lighthouse`.
3. **Postgres backups.** Coolify can schedule backups via its UI — *do this on day one* and ship them off-box (Hetzner Storage Box, Backblaze B2, or S3). If the Hetzner box dies, the Postgres data dies with it unless backups are external.
4. **Redis persistence.** Default Redis container does not persist. RQ jobs in flight survive restarts only if `appendonly yes` is configured. Enable AOF in the compose file.
5. **Disk pressure from `check_results.raw_data`.** The JSONB blob per check is the dominant size driver. The retention cron (`PRISM_HISTORY_RETENTION_DAYS`) keeps things bounded — make sure it's running.

Vercel deploys the Next.js frontend on push to `main`. `prism.oriverse.world` CNAME points to Vercel; the Vercel project proxies `/api/*` to `api.prism.oriverse.world` (the FastAPI service).

## Internal-first launch — Oriverse property checklist

Before public launch, every Oriverse property must score A or A+ on Prism. The dogfood script is `scripts/scan_all_oriverse.py` and it scans the full property list, writes a CSV report, and posts a Slack summary. Properties to fix:

1. `auris.oriverse.world`
2. `qore.oriverse.world`
3. `deyhearme.com`
4. `pathora.cc`
5. `lyriclab.app` (or current domain)
6. `casacomfort.com.ng`
7. `alkebu-lan.oriverse.world`
8. `geo.oriverse.world`
9. `forge.oriverse.world`
10. `itan.oriverse.world`
11. `pulpit.oriverse.world`
12. `visioneer.oriverse.world`
13. `postsync.oriverse.world`
14. `oriverse.world` (main brand site)
15. The classified sixth-division property
16. The Nio personal portfolio (`shadrachomene.com` or current)

Each property's fix-up generates a remediation case study that doubles as a launch blog post.

## Build status

| Phase | Target | Status |
|-------|--------|--------|
| PRD locked | v1.1 | ✅ |
| Scaffolded (local; awaiting `git init` + push to GitHub) | Week 1 | ✅ |
| Postgres schema + Alembic migrations | Week 1 | ✅ |
| Check engine framework | Week 1 | ✅ |
| 12 security checks | Week 1-2 | ✅ |
| 5 infrastructure + 4 hygiene checks | Week 2 | ✅ |
| SSE streaming + Redis pub/sub | Week 2 | ✅ |
| Lighthouse worker pool (subprocess + parsing) | Week 3 | ✅ |
| Scoring + grader (with critical-severity cap) | Week 3 | ✅ |
| Dashboard MVP (paste-URL hero, live results, expandable remediation, history) | Week 4 | ✅ |
| GitHub Action (action.yml + Node entrypoint) | Week 5 | ✅ |
| Webhook handler + badge SVG endpoint + metrics | Week 5 | ✅ |
| IP rate limiter + scheduler + alert dispatcher (self-host) | Week 5 | ✅ |
| Retention pruning + cert-expiry monitor | Week 5 | ✅ |
| 17+ remediation cards (target 50 — long tail authoring continues) | Week 6 | 🟡 |
| Internal dogfood (16 properties to A+) | Week 6 | ☐ |
| Self-host docs + `docker-compose.yml` polished | Week 6 | ✅ |
| `git init` + push to public GitHub repo | Week 6 | ☐ |
| Tag v0.1.0 + soft launch | Week 6 | ☐ |
| Public launch (Show HN + Product Hunt + r/selfhosted) | Week 8 | ☐ |

Code is in place for everything ✅'d; what's left for v1 launch is content (more cards), `git init` + push to GitHub, the Oriverse-property dogfood pass, and the launch sequence itself.

## Related Oriverse documents

- `PRISM_PRD.md` — Full v1.1 product requirements
- `docs/ARCHITECTURE.md` — Deeper system design (to be written week one)
- `docs/CHECKS.md` — Per-check spec, severity rationale, weight justification
- `docs/REMEDIATION_AUTHORING.md` — How to write a remediation card
- `docs/SELF_HOSTING.md` — End-to-end self-host guide

---

**Built by Oriverse Systems.** *Create your universe.* Licensed MIT.
