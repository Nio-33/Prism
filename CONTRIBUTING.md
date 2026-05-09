# Contributing to Prism

Three high-impact ways to contribute right now:

## 1. Add a remediation card

Cards are Markdown files in `backend/app/remediations/library/<check_id>/<stack>.md`.

Pick a check that doesn't have a card for your favorite stack (Vercel, Netlify, Cloudflare, Nginx, Apache, Caddy, AWS CloudFront), write the card, open a PR. No code, no setup — just text.

See [docs/REMEDIATION_AUTHORING.md](docs/REMEDIATION_AUTHORING.md) for the format.

## 2. Add a check

A check is a Python module in `backend/app/checks/<category>/<check>.py` that subclasses `BaseCheck`. Existing checks (`security.hsts`, `infrastructure.redirects`, etc.) are good templates.

See [docs/CHECKS.md](docs/CHECKS.md) for the design contract.

## 3. Fix a bug or add a feature

- Issues with the `good first issue` label are scoped for first-time contributors.
- For non-trivial features, open an issue first to align on direction.

## Dev setup

```bash
git clone https://github.com/Oriverse/prism.git
cd prism

# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
docker compose -f ../infra/docker-compose.dev.yml up -d
alembic upgrade head
uvicorn app.main:app --reload

# Worker (separate terminal — see the macOS note below)
rq worker --url redis://localhost:6379/0 default lighthouse

# Tests
pytest

# Frontend
cd ../frontend
npm install
npm run dev
```

### macOS dev gotcha

If you run the RQ worker on macOS without Docker, you'll see the worker
crash on the first job with `objc[…]: +[NSNumber initialize] may have been
in progress in another thread when fork() was called. … Crashing instead.`

This is the macOS Objective-C runtime not being fork-safe, and RQ uses
`fork()` to spawn job processes. Linux (and the docker-compose stack) are
unaffected. Workaround for local dev:

```bash
OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES rq worker --url redis://localhost:6379/0 default lighthouse
```

## What we won't merge

- New feature flags or hidden behavior toggles. Choose one default and ship it.
- Backwards-compatibility shims for hypothetical future requirements.
- Code that requires a third-party SaaS to function (Firebase, etc.). The OSS distribution must run with no external dependencies beyond the docker-compose stack.
- "Improvements" to the brand voice or dashboard tone without alignment first.

## License

By contributing, you agree your contributions are licensed under MIT, the same as the project.
