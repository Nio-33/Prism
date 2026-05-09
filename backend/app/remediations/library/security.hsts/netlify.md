---
check_id: security.hsts
stack: netlify
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Strict-Transport-Security is missing or too weak.

## Why it matters

Without HSTS, the first request to your domain (or any http:// link to it) goes over plaintext. HSTS forces the browser to upgrade silently for the configured duration.

## Fix

Netlify reads custom headers from a `_headers` file at the root of your published site (or `public/_headers` if you have a build step that publishes from `public/`).

Add or edit `_headers`:

```
/*
  Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
```

Netlify also supports headers in `netlify.toml` if you prefer:

```toml
[[headers]]
  for = "/*"
  [headers.values]
    Strict-Transport-Security = "max-age=31536000; includeSubDomains; preload"
```

Deploy. Headers apply on the next deployment.

## Verify

```bash
curl -sI https://your-domain.example | grep -i strict-transport-security
# strict-transport-security: max-age=31536000; includeSubDomains; preload
```

Re-scan in Prism.

Once confirmed live for at least a week and you're sure every subdomain is HTTPS-ready, submit your domain to the [HSTS preload list](https://hstspreload.org/).
