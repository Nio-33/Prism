---
check_id: security.permissions_policy
stack: generic
severity: low
last_reviewed: 2026-05-08
---

## What's broken

Your responses don't include a `Permissions-Policy` header (or include only the legacy `Feature-Policy`).

## Why it matters

Permissions-Policy declares which browser features (camera, microphone, geolocation, payment, fullscreen, etc.) the page and any embedded iframes are allowed to use. Without it, every feature defaults to "available" — which most pages don't actually need, and which gives compromised iframes (third-party ads, embeds) more attack surface than they need.

This is a low-severity check because the practical impact requires another vulnerability to chain off of. It's good hygiene; it's not the difference between safe and exploited.

## Fix

For most static-content sites, a deny-everything baseline is safe and removes 90% of the risk:

```
Permissions-Policy: accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()
```

Add allows only for features the page actually uses:

```
Permissions-Policy: camera=(self), microphone=(self), geolocation=(self), accelerometer=(), gyroscope=(), payment=()
```

The `(self)` syntax means "this origin only" — same-origin scripts can use it but iframes can't. `()` means "nobody". `*` means "anyone, including iframes".

### Per-stack

**Vercel** (`vercel.json`):
```json
{ "key": "Permissions-Policy", "value": "camera=(), microphone=(), geolocation=()" }
```

**Nginx**:
```nginx
add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
```

**Express**:
```javascript
app.use((req, res, next) => {
  res.setHeader("Permissions-Policy", "camera=(), microphone=(), geolocation=()");
  next();
});
```

## Verify

```bash
curl -sI https://your-domain.example | grep -i permissions-policy
```

Re-scan in Prism.

## Reference

The full directive list is at [w3c/webappsec-permissions-policy](https://github.com/w3c/webappsec-permissions-policy/blob/main/features.md). New features are added regularly — review the list when you next refresh this header.
