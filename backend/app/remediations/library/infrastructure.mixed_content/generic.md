---
check_id: infrastructure.mixed_content
stack: generic
severity: medium
last_reviewed: 2026-05-08
---

## What's broken

Your HTTPS page references `http://` URLs in `src` or `href` attributes — typically images, scripts, or stylesheets loaded from non-HTTPS origins.

## Why it matters

Modern browsers block mixed *active* content (scripts, iframes) outright and either block or warn on mixed *passive* content (images, audio, video). The result: broken images at best, broken pages at worst, plus a security indicator that erodes user trust.

## Fix

The Prism scan output lists every offending URL. For each one:

1. **Try HTTPS first.** Most third-party assets are HTTPS-available — change `http://` to `https://`. Confirm the resource still loads.

2. **If the third-party doesn't support HTTPS**, find a replacement. Almost every CDN-hosted asset has an HTTPS mirror in 2026. Hosting a tiny image or font on your own origin is fast and avoids the dependency entirely.

3. **For your own assets**, fix the source — usually a hardcoded protocol in HTML, a config value, or a CMS setting that still says `http://`.

4. **For lots of legacy references**, add a Content-Security-Policy that auto-upgrades:

```
Content-Security-Policy: upgrade-insecure-requests
```

This tells the browser to silently rewrite `http://` to `https://` for resource loads on the page. It's a useful migration aid — but don't rely on it permanently. Fix the source.

## Verify

Reload the page with the browser devtools console open. There should be no "Mixed Content" warnings.

```bash
# Smoke-test: pull the page and grep for stray http:// in src/href.
curl -sL https://your-domain.example | grep -E '(src|href)=["'\'']http://[^"'\'']+'
```

Re-scan in Prism — `infrastructure.mixed_content` should pass.
