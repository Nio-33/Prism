---
check_id: security.referrer_policy
stack: generic
severity: low
last_reviewed: 2026-05-08
---

## What's broken

Your responses do not set `Referrer-Policy`, or they set a loose value (`origin`, `origin-when-cross-origin`, or `unsafe-url`) that leaks the full URL on cross-origin navigations.

## Why it matters

The default browser referrer policy is `strict-origin-when-cross-origin` for most modern browsers, but explicitly setting it removes ambiguity and protects against:

- Leaking sensitive query strings to third-party sites your page links to.
- Older browsers / non-browser fetchers using more permissive defaults.
- A future browser policy regression breaking your assumed protection.

## Fix

Set the recommended modern policy:

```
Referrer-Policy: strict-origin-when-cross-origin
```

This sends the full URL only on same-origin navigations, the origin (no path) on cross-origin upgrades to HTTPS, and nothing on downgrades to HTTP.

If your site has no need to send a referrer at all, the strictest option is:

```
Referrer-Policy: no-referrer
```

Per-stack:

**Vercel** — `vercel.json`:
```json
{ "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" }
```

**Nginx**:
```nginx
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
```

**Next.js** (`next.config.js`):
```javascript
async headers() {
  return [{
    source: "/(.*)",
    headers: [
      { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
    ],
  }];
}
```

## Verify

```bash
curl -sI https://your-domain.example | grep -i referrer-policy
```

Re-scan in Prism.
