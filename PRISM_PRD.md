# Prism — Product Requirements Document

**Division:** Oriverse Systems
**Status:** Pre-build, locked for v1
**Version:** 1.1 — open-source pivot (2026-05-08)
**Owner:** Shadrach Omene (Nio), Founder & CTO
**License:** MIT
**Tagline:** *Refract every URL into its full spectrum.*

---

## 1. Product Summary

Prism is an open-source, self-hostable continuous web posture monitoring tool. It runs every URL it scans through a unified pipeline of 25+ checks across security, performance, SEO, accessibility, and infrastructure, returns a weighted letter grade (A+ to F), and ships every failed check with a copy-pasteable remediation. Anyone can paste a URL into the public hosted instance at `prism.oriverse.world` and get a scan with no signup, no account, no API key. Anyone can self-host their own Prism in minutes via a single `docker-compose.yml` to monitor their own domains continuously, behind their own firewall, with no data ever leaving their network.

Where Web-Check is a one-shot OSINT dashboard, Prism is the always-on monitor with a fix-it-now workflow. Where Detectify is a $200+/month enterprise pentest suite, Prism is free and self-hostable on any 4GB VPS. Where SecurityHeaders.com grades only HTTP headers, Prism unifies headers, TLS, DNS, cookies, performance, accessibility, SEO, and tracker hygiene under one score.

Prism is open-source from day one under the MIT license. Oriverse runs the canonical hosted instance as a free public utility — no paid tier, no premium feature, no SaaS upsell at v1. Oriverse is also the first internal user: every Oriverse property (Auris, Qore, DeyHearMe, Pathora, LyricLab, CasaComfort, Alkebu-lan, Oriverse Geo, Forge, ÌTÀN, PULPIT, Visioneer, PostSync, the main oriverse.world site) ships through Prism's monitoring before external launch. Internal usage proves the product, generates the first case study, and ensures the team eats its own dog food before asking anyone else to install it.

## 2. Problem & Insight

Every shipping team has the same blind spot. They write the code, push to production, run Lighthouse once at launch, paste the URL into SecurityHeaders.com once, get a B grade, mean to fix it, and never come back. Three months later the cert is days from expiry, a CSP that was tightened in staging never made it to prod, a third-party tracker was added without a Permissions-Policy update, and Core Web Vitals have regressed because the homepage hero is now a 2.4MB unoptimized PNG.

The reason this gap persists is not lack of tools — it's lack of one tool. Developers context-switch between Web-Check for OSINT, SecurityHeaders.com for headers, Mozilla Observatory for TLS, PageSpeed Insights for Lighthouse, DNS Checker for DNS, and Pingdom for uptime. None of them talk to each other, none of them remember yesterday, and none of them tell you what to actually do about a failure beyond a Wikipedia link.

Prism collapses the stack. One URL in, one grade out, one prioritized list of fixes, one history graph that proves the trend is moving in the right direction — and zero signup friction.

The Africa-context insight — which becomes the v2 wedge but is mentioned here because it shapes the architecture — is that every existing tool measures from US-East or EU-West vantage points. A Nigerian developer building for Nigerian users gets a 200ms LCP score from a Virginia probe and a 4.8s LCP from an actual Lagos device. None of the global tools surface this. Prism's multi-region probe (v2) measures from Lagos, Nairobi, Cape Town, US-East, and EU-West, so African builders see real numbers and global builders see whether their CDN actually reaches African edges.

## 3. Target Users

The primary user is the **indie or small-team builder shipping to production** — indie hackers, two-to-five-person startups, freelance developers managing client sites, and small agency teams. They have between one and twenty domains, deploy weekly or daily, and care about their site being fast and secure but don't have a dedicated DevOps or security engineer. They live on X, Reddit (r/SideProject, r/webdev, r/devops, r/selfhosted), and Indie Hackers. They use the public hosted instance for ad-hoc scans and self-host for continuous monitoring of their own properties.

The secondary user is the **engineering team that values open-source self-hosting** — companies with 5–50 engineers managing 20+ domains who want continuous web posture monitoring but don't want to ship their domain list and scan history to a third-party SaaS. They run Prism on their own VPS, behind their own firewall, with no data leaving their network. They want CI/CD blocking, Slack alerts, and clean reports they can produce for their auditors — and they want all of it without negotiating an enterprise contract.

The tertiary user, served from v2 onward, is the **African builder and the global team building for Africa** — Nigerian, Kenyan, Ghanaian, South African startups, plus any global team whose user base includes meaningful African traffic. They get the multi-region probe layer, NDPR compliance flags, and Paystack/local payment health checks.

## 4. Goals & Non-Goals

The v1 goals are open-source-first and tight. Prism v1 must deliver 25 working checks across security, performance, infrastructure, and hygiene; an A+ to F grade; a remediation library of 50+ copy-pasteable fixes; a working GitHub Action; a single-command `docker compose up` self-host setup; and a polished public hosted instance at `prism.oriverse.world`. Internal targets for the first 90 days post-launch: 1,000 GitHub stars, 100 self-host installs, 10,000 scans/month on the hosted instance, and 200+ public score badges in the wild.

Prism v1 explicitly has **no user accounts, no signup, no authentication, and no payment.** The product is a public utility on the hosted instance and a self-hostable monitor in the OSS distribution. There is no tier system, no API key, no per-user dashboard, and no billing surface. These were in the original v1.0 PRD and have been removed entirely in the v1.1 pivot.

Prism v1 is also explicitly not a pentest tool, not an uptime monitor, not a synthetic browser monitor, not a real-user-monitoring (RUM) product, and not a vulnerability scanner that probes for CVEs. These are adjacent product surfaces that may be added in later versions but are scoped out of v1 to keep the wedge sharp. Prism does not run authenticated scans, does not test logged-in user flows, and does not perform any active exploit attempts. Every Prism check is read-only and externally observable — the same things any internet user could see.

## 5. Core Features

### 5.1 The Check Engine

Prism v1 runs 25 checks organized into four categories. Each check is an isolated Python module that returns a structured result with a numeric score, a severity level (critical, high, medium, low, info), a human-readable status, the raw observed value, the expected value, and a link to the remediation card.

**Security checks (12):** TLS protocol versions and cipher suites, certificate chain validity and expiry, HSTS header presence and preload eligibility, Content-Security-Policy presence and strictness, X-Frame-Options or CSP frame-ancestors, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, cookie flags (Secure, HttpOnly, SameSite) on every Set-Cookie, CORS configuration, exposed ports beyond 80/443 (TCP probe of common ports), and DNS security records (SPF, DKIM, DMARC, DNSSEC, CAA).

**Performance checks (4):** Lighthouse runs against the URL in headless Chromium and surfaces the four scores — Performance, Accessibility, Best Practices, SEO — plus the underlying Core Web Vitals (LCP, INP, CLS) with their pass/needs-improvement/fail thresholds. SEO and accessibility are surfaced as first-class numbers in the dashboard alongside performance.

**Infrastructure checks (5):** Redirect chain (number of hops, mixed-protocol redirects, redirect loops), mixed content detection (HTTP resources on an HTTPS page), tech stack fingerprinting (server, framework, CMS, JS libraries via Wappalyzer-style detection), CDN identification, and server geographic location.

**Hygiene checks (4):** Third-party tracker inventory (count and identification of analytics, ad, and tag-management scripts), external script integrity (SRI hashes present), favicon and Open Graph asset presence, and robots.txt and sitemap.xml validity.

Each check has a target completion time and a hard timeout. The full scan completes in under 90 seconds for a typical site. Checks run in parallel via the RQ worker pool, not sequentially.

### 5.2 The Scoring Model

Every check produces a 0-100 score. Each check has a category weight (security checks weigh more than hygiene checks) and a severity multiplier (a critical-severity failure tanks the category score harder than a low-severity one). Category scores roll up into an overall score. Overall score maps to a letter grade: A+ (97-100), A (93-96), A- (90-92), B+ (87-89), B (83-86), B- (80-82), C+ (77-79), C (73-76), C- (70-72), D (60-69), F (below 60).

A critical-severity failure caps the category score at 70 regardless of other checks passing. This is intentional — a missing TLS cert cannot be averaged away by perfect headers.

The grade is the headline. The category breakdown is the next layer. The check list with severity-sorted failures is the third layer. The remediation playbook is the fourth layer. This information hierarchy is deliberate — a builder should be able to look at Prism for five seconds and know whether they're fine, and look for thirty seconds and know what to fix first.

Score-over-time is tracked per domain. The dashboard shows a sparkline of the last 30 days on the domain card and a full graph on the domain detail view. Score drops trigger alerts on self-hosted instances where the operator has configured alert destinations.

### 5.3 The Remediation Library

Every failed check links to a remediation card. Cards are not generic Wikipedia entries — they are opinionated, copy-pasteable fixes for the most common stacks. A failed HSTS check on a Next.js 15 site returns the exact `next.config.js` headers block. The same check on an Nginx-fronted FastAPI site returns the Nginx server block. On Cloudflare, it returns the Page Rule. On Vercel, the `vercel.json` headers entry. On Netlify, the `_headers` file syntax.

Remediation cards are versioned, authored in Markdown, and stored in the repo at `backend/app/remediations/library/`. They are read directly from disk at request time — no separate seed step into the database. Adding a new card is a PR. The library ships with 50+ cards at v1 covering the 25 checks across the seven most common deployment targets (Vercel, Netlify, Cloudflare Pages, Nginx, Apache, Caddy, AWS CloudFront). The card structure is fixed: what's broken, why it matters, severity, the fix per stack, how to verify the fix, and links to spec/standard documentation for the curious.

Because the library lives in the repo, external contributors can submit new cards via PR. This is one of the primary contributor on-ramps for the OSS project.

### 5.4 Scan Triggers

Prism scans run on four triggers.

**Manual.** A user pastes a URL into the dashboard and clicks scan. Works on the hosted instance and on any self-hosted instance. No login required, no API key required.

**Scheduled.** *Self-hosted only.* The operator configures a list of domains to monitor in `prism.config.yaml` (or via env vars) with per-domain cron schedules. The hosted public instance does not run scheduled scans for anonymous users — abuse and cost would be unbounded — but anyone can re-scan any domain on demand at any time, and the result of any prior scan is permanently URL-addressable.

**CI/CD via GitHub Action.** A `prism-action` runs on pull request and exposes the scan grade as a check; teams can configure a minimum grade threshold below which the action fails the PR. The action calls either the public hosted instance (no auth, IP rate-limited) or a configured self-hosted endpoint URL (with an optional shared secret). The GitHub Action is a strategic feature — it is the moment Prism stops being a tool you remember to use and becomes infrastructure that runs without you. It also creates the viral mechanic: every public repo using `prism-action` shows the Prism badge in its README.

**Webhook.** Vercel/Netlify/custom deploy hooks POST to `/api/webhooks/deploy` with a domain and an optional commit SHA, triggering an immediate scan. Self-hosted instances can configure a shared secret in env (`PRISM_WEBHOOK_SECRET`) for webhook validation.

### 5.5 Alerts & Notifications

Alerts are a self-hosted-only feature at v1. The operator configures webhook destinations (Slack, Discord, generic outbound webhook, email via Resend) and per-domain alert rules in `prism.config.yaml`. Score-drop alerts and cert-expiry alerts fire to the configured destinations. All alerts are configurable per domain — alert on any drop, alert only on category drops, alert only when grade letter changes, alert only on critical severity new failures.

The hosted public instance does not provide alerts at v1. Without user accounts there is no alert recipient. A future v1.5 feature may add a lightweight email-subscription model on the hosted instance (provide an email, receive alerts for that one domain only, no other account data captured) but is scoped out of v1.

Cert expiry alerts are first-class on self-hosted instances — Prism warns at 30, 14, 7, and 1 day(s) before TLS cert expiration regardless of overall score, because a cert about to expire is the most common high-impact production incident in this category and the easiest to prevent.

### 5.6 Public Score Badges

Every scanned domain gets a public-facing score badge URL: `prism.oriverse.world/badge/<domain>.svg` on the hosted instance, or `<your-prism-url>/badge/<domain>.svg` on a self-hosted one. The badge updates automatically with the latest scan score. Badges link back to the full scan result page on the issuing instance — this is the marketing engine for the canonical hosted instance and a practical "click here for details" affordance for self-hosters embedding the badge in their own README.

Badges are SVG, cacheable at the CDN edge for 5 minutes, and styled in two variants — minimal (just the grade) and full (grade plus category breakdown). All badges show a "Powered by Prism" footer with a link to the issuing instance.

### 5.7 Open API

The Prism API is open and unauthenticated at v1. Anyone can trigger a scan, fetch a scan result, fetch domain history, fetch the remediation card library. REST, JSON, **rate-limited per IP** on the hosted instance to prevent abuse (default: 60 scans/hour/IP, configurable). The same API powers the dashboard, the GitHub Action, the webhook handler, and any third-party integration. SDKs for Python and JavaScript ship at v1.1 (post-launch).

The "no auth" decision is deliberate. Removing the API key gate removes the single biggest piece of friction between a developer trying Prism for the first time and a working integration. Rate-limiting by IP is sufficient defense for the hosted instance; self-hosters can configure their own limits or remove them entirely.

## 6. Open Source & Hosting

Prism is licensed MIT. The repo is `github.com/Oriverse/prism` (public from day one of build). Anyone can fork, modify, redistribute, and self-host commercially without restriction.

Two deployment paths are first-class:

**Hosted.** `prism.oriverse.world` — Oriverse runs the canonical instance as a free public utility. Anyone can scan any URL, view results, fetch badges, hit the API. Rate-limited by IP. Funded by Oriverse as a community resource and as the visible reference deployment of the project. The hosted instance is the marketing surface for the OSS project — it's the live demo, the Show HN link, the bait for "I scanned [popular site] and here's the grade" social posts.

**Self-hosted.** A single `docker-compose.yml` brings up the FastAPI backend, the Lighthouse worker, Redis, Postgres, and the Next.js frontend on any Linux box with Docker. Default config works out of the box; `prism.config.yaml` configures monitored domains, schedules, and alert destinations. Recommended host: any 4GB+ VPS (Hetzner CPX22, DigitalOcean 4GB droplet, Linode 4GB, or equivalent). Coolify is the recommended deployment manager but is not required.

There is no paid tier, no premium feature, no SaaS upsell at v1. Future revenue mechanics may be added in later versions — managed-hosting plans for teams that want zero-ops without losing control, priority-queue access on the canonical hosted instance, sponsorship of the project — but they are out of scope here. The product at v1 is fully usable, fully featured, and fully free for everyone.

## 7. Tech Stack & Architecture

The stack is chosen to be reproducible by any self-hoster. There are no proprietary cloud dependencies in the data path — everything that holds user-relevant state (Postgres, Redis) runs as a service in the same `docker-compose.yml` as the application code.

**Backend.** FastAPI (Python 3.11+) for the API and scan orchestration. RQ on Redis for the worker queue. Each check is a discrete job; a scan is a parent job that fans out to ~25 child jobs and aggregates results. Workers run on the existing Hetzner CPX22 (Coolify-managed) for the canonical hosted instance, with horizontal scaling planned for month two if scan volume demands it.

**Database.** Postgres 16 in the same `docker-compose.yml` as the rest of the stack. Schema migrated via Alembic. Holds domains, scans, check_results, and rate-limit counters. Self-hosters get the identical setup via `docker compose up`. Postgres was chosen over Firestore (the original v1.0 PRD's pick) because the OSS pivot rules out proprietary cloud DBs in the data path — self-hosters cannot self-host Firestore, contributors should not need a GCP project to run tests, and the access patterns here (per-domain time-series history) are exactly what a relational DB indexed on `(domain, triggered_at DESC)` is best at.

**Worker queue.** Redis 7. Ships in docker-compose alongside Postgres. RQ workers consume scan and check jobs.

**Frontend.** Next.js 15 (App Router), Tailwind CSS, GSAP for the prism refraction loading animation and score-reveal motion. The canonical hosted instance deploys the frontend to Vercel. Self-hosters can run the Next.js app in the same docker-compose stack via `next start` or deploy it to their preferred frontend host. Dark mission-control aesthetic with `#E8FF52` electric lime-yellow as the primary accent.

**Real-time scan streaming.** Server-Sent Events (SSE) from the FastAPI backend. As each check completes, the worker writes the result to Postgres and publishes a notification to a Redis pub/sub channel; the SSE endpoint subscribes to that channel and forwards events to the browser, which renders results live as they stream in. SSE was chosen over WebSockets because the data flow is one-way (server → browser), HTTP-native, works through any reverse proxy without configuration, and is dramatically simpler to implement and debug.

**No authentication.** No user accounts, no signup, no login, no API keys, no Firebase. Abuse prevention is IP-based sliding-window rate limiting backed by Redis, applied as FastAPI middleware. Self-hosters can tune the limits via env or remove them entirely.

**Lighthouse.** Headless Chromium runs in a dedicated worker container (`prism-lighthouse`) because Lighthouse is heavyweight and benefits from process isolation. Container image based on `puppeteer/puppeteer:latest` with Lighthouse installed. Memory-isolated with `--shm-size=2gb` set in the Coolify container config. The Lighthouse workload is the single component most likely to migrate to a managed service (Browserless, BrowserCat) if the canonical hosted instance hits scale economics that the Hetzner box can't sustain — the rest of the stack is light enough to stay on Hetzner indefinitely.

**TLS and DNS checks** use Python's `ssl`, `cryptography`, `dnspython`, and direct socket probes. No third-party SSL Labs dependency in v1 — Prism does its own analysis to avoid rate limits and keep the cost structure clean.

**Tech stack fingerprinting** uses a Wappalyzer-compatible ruleset (open data) executed server-side against the response body and headers.

**Email (optional).** Resend. Self-hosters configure their own `RESEND_API_KEY` in env if they want email alerts; if not configured, email alerts are silently disabled. The canonical hosted instance does not currently use email at v1.

**Deployment.** Canonical hosted instance: FastAPI + workers + Postgres + Redis on the existing Hetzner CPX22 (`157.180.26.254`) via Coolify. Next.js frontend on Vercel. Self-hosters: any Docker-capable host with 4GB+ RAM. The single command `docker compose up -d` brings up the full stack. Domains: `prism.oriverse.world` for the canonical hosted app, with `prism.dev` (or similar) reserved for the eventual standalone brand domain.

**Observability.** Sentry for backend errors (optional — self-hosters provide their own DSN; default behavior is no Sentry). Vercel Analytics for the canonical hosted frontend. Custom Prometheus-compatible metrics endpoint at `/metrics` on the FastAPI service for scan latency and queue depth tracking.

**Architecture diagram (textual):**

A user submits a scan via the Next.js dashboard, the GitHub Action, or the webhook. The request lands at the FastAPI API, which checks the IP rate limit in Redis and enqueues a `scan` parent job in RQ. The scan worker picks up the parent job, fans out 25 check jobs across the worker pool, and a separate Lighthouse worker pool handles the headless Chromium runs. Each check writes its result to the Postgres `check_results` table as it completes and publishes a notification to a Redis pub/sub channel. The dashboard, connected via SSE to the FastAPI backend, receives those events in real time and renders results live. When all checks are done (or timeout), the scan worker computes the rolled-up category and overall scores, writes the final scan record, and triggers post-scan handlers — alert webhooks for self-hosters with configured destinations, badge cache invalidation, and the score-drop record for trend tracking.

## 8. Data Model (Postgres)

The schema is straightforward relational. Migrations live in `backend/migrations/` and are run by Alembic on container startup.

**`domains`** — `domain TEXT PRIMARY KEY, first_scanned_at TIMESTAMPTZ, last_scanned_at TIMESTAMPTZ, latest_scan_id UUID, latest_score INT, latest_grade TEXT, latest_category_scores JSONB`. Every scanned domain gets a row. The `latest_*` columns are denormalized for fast badge and dashboard reads — they're updated atomically when a scan completes.

**`scans`** — `scan_id UUID PRIMARY KEY, domain TEXT REFERENCES domains, triggered_at TIMESTAMPTZ, completed_at TIMESTAMPTZ, trigger_source TEXT (manual | scheduled | github | webhook), status TEXT (queued | running | completed | failed | timeout), overall_score INT, grade TEXT, category_scores JSONB, source_ip INET`. Indexed on `(domain, triggered_at DESC)` for the history-graph queries. The `source_ip` column supports the IP rate-limiter and abuse triage.

**`check_results`** — `check_result_id UUID PRIMARY KEY, scan_id UUID REFERENCES scans ON DELETE CASCADE, check_id TEXT, status TEXT (pass | warn | fail | error), score INT, severity TEXT, observed_value TEXT, expected_value TEXT, raw_data JSONB, remediation_id TEXT`. Indexed on `scan_id` for fast scan-result reads. The `raw_data` JSONB is the dominant size driver and the first target of retention pruning.

**`monitored_domains`** *(self-host only)* — `domain TEXT PRIMARY KEY, schedule TEXT (cron expression), alert_config JSONB, custom_check_rules JSONB, next_scan_at TIMESTAMPTZ`. Populated from `prism.config.yaml` on startup; the scheduler cron polls this table every minute.

**`rate_limits`** — `key TEXT PRIMARY KEY, window_start TIMESTAMPTZ, count INT`. Sliding-window IP rate limiter. Keys are typically `ip:<address>` or `domain:<host>`.

Old scans are pruned by a daily cron job. Default retention is 30 days for the canonical hosted instance and 365 days for self-hosters, configurable via `PRISM_HISTORY_RETENTION_DAYS`.

There are no `users`, `subscriptions`, or `api_keys` tables — those existed in the v1.0 PRD and were removed in the OSS pivot.

## 9. Onboarding Flow

There is no onboarding because there is no signup. The flow is:

1. Land on the hosted instance (or your self-hosted URL).
2. Paste a URL into the hero input.
3. Watch results stream in live as checks complete (this is the wow moment, replacing the "empty state dashboard" trap most SaaS products fall into).
4. See the grade, category breakdown, and severity-sorted failed checks.
5. Click any failed check to view the remediation card with copy-pasteable fixes for your stack.
6. Optionally bookmark the scan-result URL or grab the public score badge.

The first scan is the activation moment, and there is nothing else to do — no account to create, no card to enter, no email to provide. The product works in five seconds. Most users will paste a domain they own and get a B or C grade. The remediation card for the worst failure is the engagement path — once a user fixes one thing because of Prism, they come back. Internal tracking: time-to-first-fix is the north-star activation metric, tracked per-domain.

For self-hosters: clone the repo, copy `.env.example` to `.env`, edit `prism.config.yaml` to list the domains to monitor and the alert destinations, run `docker compose up -d`. The full stack is up in under a minute. The README walks through this end-to-end with screenshots.

## 10. Go-to-Market

The launch sequence treats the GitHub repo and the canonical hosted instance as a coordinated pair — the repo is the artifact, the hosted instance is the live demo.

**Pre-launch (weeks one and two of build).** Public repo from day one. Landing page live at `prism.oriverse.world` with a "scan any URL now" hero — the hosted instance itself is the marketing page, no separate static site. Build-in-public threads on X (@nio_codex) showing the score engine, the remediation library, and the prism refraction UI. Target: visible repo activity (commits, issues, contributors) and 200 GitHub stars before MVP completion.

**Soft launch (week six, MVP ready).** Polish the hosted instance. Run Prism against ten high-profile sites and post the public scan reports as bait — "I scanned [popular site] and here's what I found." Ethical: only public, externally observable data; no exploitation, no naming-and-shaming with intent to harm; the framing is "here's a free audit, here's how to fix it." Announce on X and LinkedIn (Shadrach Omene engineering framing — "I built and open-sourced a thing"). Post in r/SideProject, r/webdev, r/selfhosted, r/SaaS.

**Public launch (week eight).** Tag `v0.1.0`. Show HN. Product Hunt launch (open-source projects do well on PH if the product is concretely usable in seconds, which Prism is). Indie Hackers post. Coordinated push from Nio's three personas (LinkedIn engineering, X build-in-public, Instagram visual). Target: 1,000 GitHub stars, 100 self-host installs (tracked via opt-in anonymous telemetry — IP-based install counter with no PII), 10,000 hosted-instance scans in the first 30 days.

**Sustained growth (month two onward).** Content engine — weekly blog post on `prism.oriverse.world/blog` covering one specific check in depth ("The CSP gotchas nobody warns you about", "Why your Lighthouse score lies on mobile", "TLS 1.0 is still out there in 2026 — here's how to find it on your stack"). Each post links to the remediation card and to a free Prism scan. SEO target: rank for "[check name] fix" queries. The badge link-back mechanic compounds — every public badge in the wild is a backlink to the canonical hosted instance.

**Africa wedge launch (month four).** When the multi-region probe layer ships, run a coordinated PR push targeting African tech press (TechCabal, Techpoint Africa, Disrupt Africa) on the angle "African builders finally measure what their users actually experience."

## 11. Success Metrics

Success metrics are reframed for the OSS pivot. Revenue is not a v1 metric.

**Build phase (weeks one to six):** ship 25 working checks, ship 50 remediation cards, all 16 Oriverse properties scanned and brought to A or A+, GitHub Action functional and tested on Pathora's repo, public repo with passing CI and ≥200 stars before MVP completion.

**Launch phase (months one to three):** 1,000 GitHub stars, 100 self-host installs, 10,000 hosted-instance scans/month, 200+ public badges in the wild as a leading indicator of organic acquisition, 95th-percentile scan completion under 90 seconds, less than 1% scan failure rate.

**Growth phase (months four to twelve):** 5,000 GitHub stars, 1,000 self-host installs, 100,000 hosted-instance scans/month, blog content ranking on page one for ten "[check] fix" queries, 20+ external contributors with merged PRs, partnerships announced with at least one major African tech-media outlet.

The north-star metric is **time-to-first-fix** — the time between a domain's first scan and the first subsequent re-scan that shows a previously-failed check now passing. Tracked per-domain (no users to track per). This metric captures the entire activation thesis: the product creates value when someone fixes something because Prism told them to. Time-to-first-fix under 24 hours is the activation threshold; domains that hit it are 4-5x more likely to keep coming back.

## 12. Risks & Open Questions

The competitive risk is real but the OSS pivot adds defensive depth. SecurityHeaders.com has brand recognition. DebugBear has a head start on performance. Detectify has enterprise distribution. Prism's defenses are the unification, the OSS-and-self-hostable distribution model, the fix-it-now workflow, and — eventually — the Africa-context layer that incumbents will not build. Open-sourcing the project also raises the bar for incumbent response: they are unlikely to open-source their flagship products to compete, and the segment of buyers who specifically want self-hosting cannot be served by closed-source SaaS at any price.

The technical risk is Lighthouse cost and reliability on the canonical hosted instance. Headless Chromium is heavy; running it at scale on Hetzner without spilling over into a managed service like Browserless or BrowserCat needs careful capacity planning. The mitigation is the separate Lighthouse worker pool, the `--shm-size=2gb` setting, and the willingness to migrate that workload to a managed service if economics demand it. Self-hosters run their own Lighthouse on their own hardware and self-throttle naturally — the canonical hosted instance is the only deployment that bears this risk.

The abuse risk on the public hosted instance is the new failure mode introduced by removing authentication. A bad actor could try to use the hosted instance as a DDoS reflector against a target domain by triggering thousands of scans of the same victim. The mitigations are: (a) IP-based sliding-window rate limiting on scan triggers (default 60/hour), (b) per-domain rate limiting independent of the triggering IP (one scan per domain per minute regardless of source), (c) respect for a target-domain `prism-scan: deny` opt-out header if encountered, and (d) clear logging so abuse patterns surface and can be banned. None of this matters on self-hosted instances where the operator controls the traffic.

The compliance risk is now minimal. Prism collects no user data — there is no PII, no account, no email captured at signup (because there is no signup). Scan results are externally-observable data only. Terms of Service for the hosted instance are minimal: no warranty, target-domain ownership is the user's responsibility, rate limits apply.

The open question for v1 is **how much of the alert system to build before launch.** Without users, alerts only make sense in self-hosted mode where the operator configures a destination. The current call: ship Slack/Discord/generic-webhook/Resend-email alerts for self-hosters in v1, defer the hosted-instance email-subscription model to v1.5.

The second open question is whether to ship a Chrome extension at v1 or v1.1. A "scan this page" browser extension would be a strong viral surface but adds a maintenance burden. Current call: defer to v1.1.

The third open question is whether to expose a `prism.config.yaml` admin UI for self-hosters or keep configuration purely file-driven for v1. File-driven is simpler to ship and more comfortable for the ops-minded buyer who is the natural self-host audience. Current call: file-driven only at v1; a web admin can come in v1.5 if community demand surfaces.

## 13. Build Plan (Six-Week MVP)

**Week one.** Scaffold FastAPI backend, Postgres schema (Alembic migrations), RQ worker queue, Redis. Build the check engine framework (base check class, registry, parallel execution, result aggregation). Implement the first ten security checks (TLS, cert, HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, cookie flags, CORS). CLI runner for local testing. Repo public, README scaffolded, CI green.

**Week two.** Implement remaining security checks (exposed ports, DNS records). Implement infrastructure checks (redirect chain, mixed content, tech stack, CDN, server location). Implement hygiene checks. Build the SSE streaming endpoint and Redis pub/sub plumbing.

**Week three.** Stand up the Lighthouse worker pool with headless Chromium. Implement performance checks. Build the scoring engine and grade computation. Wire up the FastAPI endpoints for scan trigger, scan result, domain history.

**Week four.** Next.js dashboard scaffold with dark mission-control theme. Build the URL-scan UI, the streaming results view (SSE-connected), the domain detail page with history graph, and the remediation card viewer. GSAP prism refraction animation for the loading state.

**Week five.** Build the GitHub Action (Node.js, calls Prism API, exposes grade as a check). Build the webhook handler for Vercel/Netlify deploys. Build the public badge SVG endpoint. Wire up Resend for self-hosted email alerts and the Slack/Discord webhook handlers. IP-based rate limiting middleware. Author `prism.config.yaml` schema and the self-host scheduler.

**Week six.** Internal dogfooding — scan all 16 Oriverse properties, fix everything below A grade, write the case study. Author the first 50 remediation cards. Polish the canonical hosted instance UX. Polish self-host docs (README walkthrough, `docker-compose.yml`, `.env.example`, `prism.config.yaml.example`). Write 5 launch blog posts. Tag `v0.1.0`. Soft launch.

**Post-launch month one.** Public launch on Show HN, r/selfhosted, Product Hunt, Indie Hackers. Bug-fix and stability sprint. Triage GitHub issues and PRs. Aim for 1,000 stars, 100 self-host installs, 10,000 hosted scans.

**Post-launch month two.** Expand check library based on community requests. Improve self-host UX based on issues filed. Ship Python and JavaScript SDKs for the open API. Add custom check rules. Begin v2 design — multi-region probe, Africa-context checks, Chrome extension, optional email-subscription alerts on the hosted instance.

## 14. Brand & Visual Identity

The name **Prism** does the conceptual work. The visual identity extends it: a triangular prism refracting a single beam (the URL) into a spectrum (the check categories). The spectrum colors are derived from the Oriverse palette with `#E8FF52` electric lime-yellow as the dominant beam color. The prism logomark is geometric, monoline, and works at favicon scale.

The dashboard is dark mission-control: near-black background (`#0A0A0F`), high-contrast white text, `#E8FF52` for primary actions and the score number, category-coded colors for the spectrum bands, monospace numerals for scores and timings, and clean sans-serif (Inter or DM Sans) for body. Loading states use the prism refraction animation — a beam splits into the spectrum as checks complete.

The voice is technical, precise, and unfussy. Prism does not over-promise. It does not use security-vendor fear-mongering. The product copy reads like it was written by an engineer for an engineer, because it was. The marketing site ships with no testimonials at launch — only real scans against real public sites, and the GitHub repo itself as the credibility signal.

---

*End of PRD.*
