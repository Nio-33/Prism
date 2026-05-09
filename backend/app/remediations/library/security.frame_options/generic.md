---
check_id: security.frame_options
stack: generic
severity: medium
last_reviewed: 2026-05-08
---

## What's broken

Your responses don't include either `X-Frame-Options` or a `frame-ancestors` directive in your Content-Security-Policy. Either is sufficient — both is fine but redundant.

## Why it matters

Without one of these, attackers can embed your page in an `<iframe>` on a site they control, then trick users into clicking buttons on your site that they think are buttons on the attacker's site. This is *clickjacking* — most famously used to trick users into liking pages or transferring money.

## Fix

Pick one of:

### Option A (modern): CSP frame-ancestors

If you already have a CSP, add a `frame-ancestors` directive:

```
Content-Security-Policy: ...; frame-ancestors 'none'
```

`'none'` blocks all framing. Use `'self'` if you legitimately need to embed the page in iframes on your own origin.

### Option B (classic): X-Frame-Options

```
X-Frame-Options: DENY
```

Or `SAMEORIGIN` if you embed your own pages in iframes on your own origin.

The legacy `X-Frame-Options: ALLOW-FROM <origin>` is **not supported** by Chrome or Safari — use CSP `frame-ancestors` if you need a per-origin allowlist.

### Per-stack

**Vercel** (`vercel.json`):
```json
{ "key": "X-Frame-Options", "value": "DENY" }
```

**Nginx**:
```nginx
add_header X-Frame-Options "DENY" always;
```

**Express**:
```javascript
app.use((req, res, next) => {
  res.setHeader("X-Frame-Options", "DENY");
  next();
});
```

## Verify

```bash
curl -sI https://your-domain.example | grep -iE "(x-frame-options|frame-ancestors)"
```

You should see one of the two. Re-scan in Prism.
