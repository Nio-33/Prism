# Prism

> Refract every URL into its full spectrum. Open-source, self-hostable continuous web posture monitoring for security, performance, SEO, and infrastructure — with a fix-it-now workflow and a GitHub Action that blocks bad deploys.

**An Oriverse Systems product. MIT-licensed.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## What this is

Paste a URL. Get a grade. Get a list of fixes.

Prism runs 25+ checks across security, performance, SEO, accessibility, and infrastructure, returns a weighted A+ to F letter grade, and ships every failed check with a copy-pasteable remediation. No signup, no API key, no auth.

Two ways to use it:

- **Hosted:** [`prism.oriverse.world`](https://prism.oriverse.world) — Oriverse runs the canonical instance as a free public utility. Paste a URL, get a scan.
- **Self-hosted:** clone this repo, edit `prism.config.yaml`, run `docker compose up -d`. Full stack on your own box, behind your own firewall, with no data leaving your network.

## Quickstart (self-host)

```bash
git clone https://github.com/Oriverse/prism.git
cd prism

cp .env.example .env
cp prism.config.example.yaml prism.config.yaml
# (edit POSTGRES_PASSWORD in .env; configure monitored_domains in prism.config.yaml)

docker compose -f infra/docker-compose.yml up -d

open http://localhost:3000
```

Full self-host guide: [docs/SELF_HOSTING.md](docs/SELF_HOSTING.md).

## What's in here

```
prism/
├── backend/              # FastAPI app + workers + check engine + scoring
│   └── app/
│       ├── api/              # HTTP routes (scans, stream, badges, webhooks, …)
│       ├── checks/           # The 25 check modules
│       ├── workers/          # scan_worker, lighthouse_worker
│       ├── scoring/          # weights, grader, aggregator
│       ├── streaming/        # SSE pub/sub
│       ├── ratelimit/        # IP sliding-window middleware
│       ├── alerts/           # Slack/Discord/email/webhook dispatch (self-host)
│       ├── scheduling/       # config loader + cron scheduler (self-host)
│       └── remediations/     # Markdown remediation cards
├── frontend/             # Next.js 15 dashboard
├── github-action/        # `oriverse/prism-action` GitHub Action source
├── infra/                # docker-compose stacks
├── docs/                 # Architecture, checks, self-hosting, authoring
├── PRISM_PRD.md          # Product requirements (v1.1)
└── PRISM_README.md       # Long-form repo overview
```

## Documentation

- [PRISM_PRD.md](PRISM_PRD.md) — full product requirements (v1.1, OSS pivot)
- [PRISM_README.md](PRISM_README.md) — long-form repo guide
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — system design
- [docs/CHECKS.md](docs/CHECKS.md) — every check, its weight, what it checks
- [docs/SELF_HOSTING.md](docs/SELF_HOSTING.md) — operational guide
- [docs/REMEDIATION_AUTHORING.md](docs/REMEDIATION_AUTHORING.md) — how to write a card
- [CONTRIBUTING.md](CONTRIBUTING.md) — how to help

## License

MIT. Fork, modify, redistribute, self-host commercially. See [LICENSE](LICENSE).

---

**Built by Oriverse Systems.** *Create your universe.*
