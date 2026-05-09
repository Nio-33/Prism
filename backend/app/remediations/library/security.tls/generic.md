---
check_id: security.tls
stack: generic
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Your TLS configuration accepts deprecated protocol versions (TLS 1.0 / 1.1) or doesn't support TLS 1.3.

## Why it matters

TLS 1.0 (1999) and 1.1 (2006) have known weaknesses (BEAST, weak cipher requirements) and are deprecated by every modern browser. TLS 1.3 (2018) is meaningfully faster (1-RTT handshake, 0-RTT for resumption) and removes legacy crypto entirely. Modern operators should accept TLS 1.2 (for older clients still on 1.2) and TLS 1.3 only.

## Fix

The right fix depends on where you terminate TLS:

- **CDN-fronted (Cloudflare, Vercel, Netlify, Fastly, AWS CloudFront)** — your TLS config is set in the CDN dashboard. Find the "Minimum TLS Version" toggle and set it to `1.2`. CDNs handle TLS 1.3 negotiation automatically.

- **Your own server (Nginx, Apache, Caddy)** — set `ssl_protocols TLSv1.2 TLSv1.3` (or the equivalent in your config). See the stack-specific cards under `security.tls/`.

### Cloudflare

Dashboard → SSL/TLS → Edge Certificates → **Minimum TLS Version** → set to `1.2`. Same panel: enable **TLS 1.3** (default ON in newer accounts; verify).

### Vercel / Netlify

Both default to a sane minimum (TLS 1.2 + 1.3) on managed certs. If you're failing this check on Vercel, the most likely cause is a custom certificate config — open a support ticket if you can't find the toggle.

### Recommended cipher suite (TLS 1.2; 1.3 is auto)

```
ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305
```

Drop everything else. Mozilla's [SSL Configuration Generator](https://ssl-config.mozilla.org/) emits a current "intermediate" config for any web server.

## Verify

```bash
# TLS 1.3 should work
openssl s_client -connect your-domain.example:443 -tls1_3 < /dev/null 2>&1 | grep -E "Protocol|New, "

# TLS 1.0 should fail
openssl s_client -connect your-domain.example:443 -tls1 < /dev/null 2>&1 | grep -E "Protocol|handshake failure"
```

For an exhaustive third-party report, run [SSL Labs](https://www.ssllabs.com/ssltest/). Re-scan in Prism — `security.tls` should pass with `TLS 1.3`.
