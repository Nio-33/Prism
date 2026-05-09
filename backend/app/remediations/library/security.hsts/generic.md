---
check_id: security.hsts
stack: generic
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Strict-Transport-Security is missing or too weak.

## Why it matters

HSTS forces browsers to use HTTPS for the configured duration. Without it, the very first request to your domain over plain HTTP is interceptable.

## Fix

Configure your web server / framework / CDN to return the header on every response:

```
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
```

The three components:
- `max-age=31536000` — 1 year (>= 6 months is the minimum for preload)
- `includeSubDomains` — applies the policy to every subdomain too
- `preload` — declares your intent to be added to the [browser preload list](https://hstspreload.org/)

Stack-specific cards are available under `security.hsts/` for Vercel, Netlify, Cloudflare, Nginx, Apache, Caddy, AWS CloudFront. Pick the one that matches your deployment.

## Verify

```bash
curl -sI https://your-domain.example | grep -i strict-transport-security
```

Re-scan in Prism — `security.hsts` should now pass.
