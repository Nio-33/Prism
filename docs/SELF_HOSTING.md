# Self-hosting Prism

Prism is built to be self-hostable in one command on any 4GB+ Docker host.

## Prerequisites

- Linux host with Docker and Docker Compose v2+
- 4GB+ RAM (Lighthouse needs ~2GB headroom)
- 40GB+ disk (Postgres scan history grows; default retention is 365 days)
- Public hostname pointed at the box (optional — the API binds 0.0.0.0:8000 and the frontend is on 3000)

## Quickstart

```bash
git clone https://github.com/Oriverse/prism.git
cd prism

cp .env.example .env
cp prism.config.example.yaml prism.config.yaml

# Edit .env (POSTGRES_PASSWORD especially) and prism.config.yaml.

docker compose -f infra/docker-compose.yml up -d
```

Once the stack is up:

- API: `http://your-host:8000` (`/health` returns `{"status":"ok"}`)
- Frontend: `http://your-host:3000`
- Metrics: `http://your-host:8000/metrics` (Prometheus-compatible)

## Configuration

### `.env`

The full set is documented in `.env.example`. The ones that matter most for self-host:

- `POSTGRES_PASSWORD` — set this to something you didn't share with anyone
- `PRISM_FRONTEND_URL` — used in CORS allowlisting
- `PRISM_RATE_LIMIT_PER_HOUR` — set to `0` to disable IP rate limiting (typical for a private instance)
- `PRISM_HISTORY_RETENTION_DAYS` — how long to keep `check_results.raw_data` blobs
- `PRISM_WEBHOOK_SECRET` — shared secret for `/api/webhooks/deploy`; if unset, webhook is open
- `RESEND_API_KEY` — only needed if you want email alerts
- `SENTRY_DSN` — optional error reporting

### `prism.config.yaml`

This file is read by the scheduler service and the alert dispatcher. It declares which domains to monitor, on what cron schedule, and where to send alerts. See `prism.config.example.yaml`.

If the file is empty or missing, the scheduler does nothing — manual scans and webhook-triggered scans still work.

## Coolify-specific

If you run Coolify on the same Hetzner box (recommended Oriverse setup):

1. Create a Docker Compose Application in Coolify, point at the repo, set `infra/docker-compose.yml` as the compose file.
2. In the Coolify env vars panel, set `POSTGRES_PASSWORD` and the rest from `.env.example`.
3. Coolify's reverse proxy expects port 8000 — leave the API service binding `0.0.0.0:8000`. Don't change.
4. **Set `--shm-size=2gb` on the `lighthouse` service** in the Coolify container config UI. Without this, headless Chromium OOMs on memory-heavy pages. (The compose file declares `shm_size: "2gb"` but Coolify sometimes overrides — verify.)
5. Configure Coolify's scheduled backups: Postgres data → off-box (Hetzner Storage Box, B2, or S3). **Non-negotiable.** If the box dies, the scan history dies with it unless backups are external.

## Backups

The Postgres data lives in the `postgres_data` named volume. Back it up:

```bash
docker exec prism-postgres-1 pg_dump -U prism prism | gzip > prism-backup-$(date +%F).sql.gz
```

Ship the resulting file off-box. A daily cron + a 7-day rotation in B2 is fine.

## Upgrades

```bash
git pull
docker compose -f infra/docker-compose.yml up -d --build
```

The API container runs `alembic upgrade head` on startup, so schema migrations apply automatically. If a migration fails the API container will not start — investigate via `docker compose logs api`.

## Operational tips

- **Disk pressure** comes from `check_results.raw_data` (the JSONB blob per check). Set `PRISM_HISTORY_RETENTION_DAYS` to a value you can sustain.
- **Redis must have AOF enabled** — the compose file does this with `--appendonly yes`. Without it, RQ jobs in flight when Redis restarts are lost.
- **Scan throughput** is gated by Lighthouse, which can saturate a CPX22 at ~30 scans/hour. For higher volume, scale the `lighthouse` service horizontally (`docker compose up -d --scale lighthouse=3`) or migrate Lighthouse to a managed service like Browserless.
