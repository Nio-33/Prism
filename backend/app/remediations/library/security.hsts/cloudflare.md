---
check_id: security.hsts
stack: cloudflare
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Strict-Transport-Security is missing or too weak.

## Why it matters

Without HSTS, the first request to your domain (or any http:// link to it) goes over plaintext. HSTS forces the browser to upgrade silently for the configured `max-age`.

## Fix

Cloudflare exposes HSTS as a one-click toggle:

1. Cloudflare Dashboard → your zone → **SSL/TLS** → **Edge Certificates**.
2. Scroll to **HTTP Strict Transport Security (HSTS)**, click **Enable HSTS**.
3. Configure:
   - **Max Age**: 12 months
   - **Apply HSTS to subdomains**: ON
   - **Preload**: ON
   - **No-Sniff Header**: leave on (separate from HSTS)
4. Confirm the safety dialog and save.

If you also need this header on origin responses (for non-Cloudflare-proxied requests), set it in your origin server config too — the Nginx and Apache cards under `security.hsts/` cover that.

## Verify

```bash
curl -sI https://your-domain.example | grep -i strict-transport-security
```

Re-scan in Prism. If you also intend to submit to the [HSTS preload list](https://hstspreload.org/), wait until the header has been live for at least a week and you're sure every subdomain is HTTPS-ready before submitting — preload is one-way without an annoying delisting process.
