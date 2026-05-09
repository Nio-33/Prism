---
check_id: security.csp
stack: generic
severity: high
last_reviewed: 2026-05-08
---

## What's broken

The page either has no Content-Security-Policy, has a CSP that includes `'unsafe-inline'` or `'unsafe-eval'`, or has CSP only in report-only mode.

## Why it matters

CSP is the most important defense against cross-site scripting in 2026. A strict CSP turns an XSS bug into a missed attempt instead of a stolen session. The `'unsafe-inline'` directive defeats most of the protection — inline scripts and event handlers are exactly what an XSS payload tries to inject.

## Fix

The recommended modern pattern is **strict CSP with nonces**:

```
Content-Security-Policy: default-src 'self'; script-src 'self' 'nonce-{RANDOM}' 'strict-dynamic'; object-src 'none'; base-uri 'self'; frame-ancestors 'none';
```

Where `{RANDOM}` is a fresh per-request value (32+ bytes of crypto randomness, base64-encoded), and every legitimate inline script tag gets `nonce="{RANDOM}"`.

If you cannot use nonces (static export, no per-request rendering), fall back to:

```
Content-Security-Policy: default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none';
```

…and refactor any inline scripts into external `.js` files served from the same origin.

### Migration path

CSP is famously easy to break. The safe rollout:

1. Deploy `Content-Security-Policy-Report-Only` first with your target policy and a `report-uri` / `report-to` directive.
2. Watch reports for 1–2 weeks. Reports tell you what would break.
3. Adjust the policy to allow legitimate violations.
4. When reports go quiet, switch the header from `Report-Only` to enforcing.

## Verify

```bash
curl -sI https://your-domain.example | grep -i content-security-policy
```

Re-scan in Prism — `security.csp` should pass and report no `unsafe-inline` / `unsafe-eval`.
