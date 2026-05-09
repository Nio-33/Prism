# Checks reference

The 25 checks shipped at v1, by category. Each has an `id`, a category, a `weight` within that category, and a `severity_when_failed` that drives the critical-severity-cap-at-70 rule.

## Security (12 checks)

| ID                                  | Severity | Weight | What it checks                                                                 |
|-------------------------------------|----------|--------|--------------------------------------------------------------------------------|
| `security.tls`                      | high     | 0.10   | TLS 1.2 + 1.3 negotiation; rejects deprecated protocols.                       |
| `security.cert`                     | critical | 0.15   | Cert chain valid, hostname match, expiry > 30 days.                            |
| `security.hsts`                     | high     | 0.08   | Strict-Transport-Security present, max-age >= 6mo, includeSubDomains, preload. |
| `security.csp`                      | high     | 0.10   | Content-Security-Policy without `'unsafe-inline'` / `'unsafe-eval'`.           |
| `security.frame_options`            | medium   | 0.05   | X-Frame-Options or CSP frame-ancestors.                                        |
| `security.content_type_options`     | low      | 0.03   | X-Content-Type-Options: nosniff.                                               |
| `security.referrer_policy`          | low      | 0.03   | Referrer-Policy set to a strict value.                                         |
| `security.permissions_policy`       | low      | 0.03   | Permissions-Policy header present.                                             |
| `security.cookies`                  | medium   | 0.05   | Secure + HttpOnly + SameSite on every Set-Cookie.                              |
| `security.cors`                     | high     | 0.05   | No `ACAO=*` + `ACAC=true` combination.                                         |
| `security.ports`                    | high     | 0.06   | TCP probe of risky ports (DBs, FTP, Telnet) — should be closed.                |
| `security.dns`                      | medium   | 0.10   | SPF, DMARC, DNSSEC, CAA records present.                                       |

## Performance (1 check, multi-score)

| ID                                  | Severity | Weight | What it checks                                                                 |
|-------------------------------------|----------|--------|--------------------------------------------------------------------------------|
| `performance.lighthouse`            | low      | 1.00   | Lighthouse audit. Avg of Perf/A11y/BP/SEO + raw CWV (LCP/CLS/INP).             |

`performance.lighthouse` runs in a dedicated container (`prism-lighthouse`) because Chromium is heavy. It's dispatched via the `lighthouse` RQ queue; the scan_worker polls Postgres for the result row before aggregating.

## Infrastructure (5 checks)

| ID                                  | Severity | Weight | What it checks                                                                 |
|-------------------------------------|----------|--------|--------------------------------------------------------------------------------|
| `infrastructure.redirects`          | medium   | 0.20   | Redirect chain length, downgrades (HTTPS→HTTP), loops.                         |
| `infrastructure.mixed_content`      | medium   | 0.20   | http:// resources on https:// pages.                                           |
| `infrastructure.tech_stack`         | low      | 0.15   | Wappalyzer-style fingerprint of server/framework/CMS. Informational.           |
| `infrastructure.cdn`                | low      | 0.15   | Detects whether the response is served from a CDN.                             |
| `infrastructure.server_location`    | low      | 0.15   | Geographic location of the resolved IP. Informational.                         |

## Hygiene (4 checks)

| ID                                  | Severity | Weight | What it checks                                                                 |
|-------------------------------------|----------|--------|--------------------------------------------------------------------------------|
| `hygiene.trackers`                  | low      | 0.25   | Inventory of third-party analytics/ad/tag-manager scripts. Informational.      |
| `hygiene.sri`                       | low      | 0.20   | External `<script>` tags have `integrity` attributes.                          |
| `hygiene.og_assets`                 | low      | 0.15   | Open Graph tags + twitter:card + favicon.                                      |
| `hygiene.robots_sitemap`            | low      | 0.15   | /robots.txt and /sitemap.xml exist and look valid.                             |

## Adding a check

1. Subclass `BaseCheck` in the appropriate category subdirectory.
2. Implement `run(target) -> CheckResult`. Return graceful `WARN`/`FAIL` for expected error conditions; the runner wraps unexpected exceptions as `ERROR`.
3. Call `register(YourCheck())` at module bottom.
4. Add a remediation card under `app/remediations/library/<your.check.id>/generic.md` (and stack-specific cards as you add them).

`registry.discover()` auto-imports new modules. No additional wiring needed.
