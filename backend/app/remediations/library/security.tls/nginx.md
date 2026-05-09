---
check_id: security.tls
stack: nginx
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Your Nginx server is accepting TLS 1.0 / 1.1 connections, or has not enabled TLS 1.3.

## Why it matters

TLS 1.0 (1999) and 1.1 (2006) have known weaknesses (BEAST, POODLE, weak cipher requirements) and are deprecated by every major browser. TLS 1.3 is meaningfully faster (1-RTT handshake) and removes legacy crypto entirely. Modern operators should accept TLS 1.2 (for older clients) and 1.3 only.

## Fix

In your `server { ... }` HTTPS block (or in `nginx.conf` as a global default):

```nginx
ssl_protocols TLSv1.2 TLSv1.3;
ssl_prefer_server_ciphers off;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:DHE-RSA-AES128-GCM-SHA256:DHE-RSA-AES256-GCM-SHA384;
```

(For TLS 1.3, the cipher suites are negotiated by the client/server automatically — `ssl_ciphers` only affects 1.2.)

Reload:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

## Verify

```bash
# TLS 1.3 should succeed
openssl s_client -connect your-domain.example:443 -tls1_3 < /dev/null 2>&1 | grep "Protocol"
# Protocol  : TLSv1.3

# TLS 1.0 should fail
openssl s_client -connect your-domain.example:443 -tls1 < /dev/null 2>&1 | grep -E "(Protocol|handshake failure)"
```

Re-scan in Prism — `security.tls` should pass with `TLS 1.3`.
