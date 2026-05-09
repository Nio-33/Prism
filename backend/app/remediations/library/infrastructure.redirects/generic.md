---
check_id: infrastructure.redirects
stack: generic
severity: medium
last_reviewed: 2026-05-08
---

## What's broken

One of:
- A **HTTPS → HTTP downgrade** redirect (the worst case — silently downgrades transport).
- A **redirect loop** (request never resolves).
- A **chain longer than 3 hops** (each redirect adds a round-trip; 4+ hops indicates a misconfiguration).

## Why it matters

Redirect chains are easy to ignore but expensive to users:
- **Downgrade**: every redirect from `https://` to `http://` exposes the request URL and any cookies to anyone on the network path. There is no legitimate reason to do this in 2026.
- **Loop**: depending on the user's browser, page never loads or aborts after ~20 internal hops with a generic error.
- **Long chain**: each hop is a full round-trip. On mobile networks, 3 hops can add 2+ seconds to first paint.

The most common pattern is `http://www.example.com → http://example.com → https://example.com → https://www.example.com` — that's 3 hops where 1 would do.

## Fix

Pick one canonical URL (apex vs `www`, http vs https) and redirect everything else *directly* to it in one hop. Don't chain.

### The clean pattern

For `https://example.com` as the canonical:

| Source                       | Redirect to (one hop)              |
|------------------------------|------------------------------------|
| `http://example.com`         | `https://example.com` (308)        |
| `http://www.example.com`     | `https://example.com` (308)        |
| `https://www.example.com`    | `https://example.com` (308)        |

Use **HTTP 308 (Permanent Redirect)** to preserve the request method on POST/PUT — the older 301 sometimes gets rewritten to GET by intermediaries.

### Per-stack

**Nginx**:
```nginx
# Canonical: https://example.com
server {
    listen 80;
    listen 443 ssl http2;
    server_name www.example.com example.com;

    if ($host = "www.example.com") { return 308 https://example.com$request_uri; }
    if ($scheme = "http") { return 308 https://example.com$request_uri; }

    # ... actual server config below ...
}
```

**Cloudflare**: Page Rules / Rules → Bulk Redirects. Source: `*www.example.com/*`, Target: `https://example.com/$2`, Status: 308.

**Vercel** (`vercel.json`):
```json
{
  "redirects": [
    { "source": "/(.*)", "has": [{ "type": "host", "value": "www.example.com" }],
      "destination": "https://example.com/$1", "permanent": true }
  ]
}
```

### Loop diagnosis

If the scan reports a loop, the most common causes:
- Two services both terminating TLS and each thinking the other is the origin.
- A Cloudflare Page Rule that redirects to a URL that hits the same Page Rule again.
- An app-layer redirect (e.g., Next.js `redirects()`) firing on the destination of an Nginx redirect, sending the request back to the source.

Trace the chain manually with `curl -I -L --max-redirs 10 http://your-domain.example` and find where it loops.

## Verify

```bash
curl -sI -L --max-redirs 5 http://your-domain.example
# Each Location: header should be the final HTTPS canonical, not another redirect.
```

Re-scan in Prism — `infrastructure.redirects` should pass with `1 hop` (or `0 hops` if the original request matches your canonical).
