---
check_id: security.csp
stack: nginx
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Your Nginx server is not setting a strict Content-Security-Policy, or the one it sets allows `'unsafe-inline'`.

## Why it matters

CSP without `unsafe-inline` is the strongest XSS mitigation available to browsers. Every modern browser respects it.

## Fix

For sites that don't render dynamic per-request HTML (static-only or CDN-fronted), Nginx can't generate a per-request nonce — your CSP needs to be nonce-free and rely on `'self'` and explicit external origins.

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.example;

    # ... ssl_*, etc.

    add_header Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: https:; font-src 'self' https:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'" always;
}
```

For sites where Nginx is fronting a dynamic backend that *can* generate nonces (Rails, Django, Laravel), prefer to set CSP from the application layer so the nonce in the header matches the nonce in the inline `<script nonce="...">` tags.

### Migration path (report-only first)

```nginx
add_header Content-Security-Policy-Report-Only "default-src 'self'; report-uri /csp-report" always;
```

Watch the reports for a week, fix violations, then flip to enforcing.

Reload Nginx:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

## Verify

```bash
curl -sI https://your-domain.example | grep -i content-security-policy
```

Re-scan in Prism.
