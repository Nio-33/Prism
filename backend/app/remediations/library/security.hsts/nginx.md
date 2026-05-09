---
check_id: security.hsts
stack: nginx
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Your Nginx server block does not return `Strict-Transport-Security`.

## Why it matters

Without HSTS, the first request to the domain over HTTP is interceptable. HSTS pins the browser to HTTPS for the configured `max-age`.

## Fix

Add this `add_header` line inside the HTTPS `server { ... }` block. **Note:** `add_header` in Nginx does NOT inherit when child blocks set their own headers — repeat the directive in any nested `location` block that overrides headers.

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.example;

    # ... ssl_certificate, ssl_certificate_key, etc.

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;

    # ... rest of config
}
```

The `always` flag ensures the header is sent even on error responses (4xx/5xx), which Nginx would otherwise strip.

Reload Nginx:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

## Verify

```bash
curl -sI https://your-domain.example | grep -i strict-transport-security
# strict-transport-security: max-age=31536000; includeSubDomains; preload
```

Test on an error path too (since `always` was the fix for that case):

```bash
curl -sI https://your-domain.example/this-does-not-exist | grep -i strict-transport-security
```

Both should show the header. Re-scan in Prism.
