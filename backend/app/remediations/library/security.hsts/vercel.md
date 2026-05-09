---
check_id: security.hsts
stack: vercel
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Your site does not return a `Strict-Transport-Security` header (or returns one with a too-short `max-age` or without `includeSubDomains`). Modern browsers will downgrade to HTTP if the user types `example.com` without the scheme, exposing the first request to interception.

## Why it matters

HSTS instructs browsers to *only ever* connect to your origin over HTTPS for the configured duration. Without it, the first request after typing the domain (or following an old http:// link) is unencrypted and can be intercepted on hostile networks. The PRISM guidance is `max-age >= 6 months`, `includeSubDomains`, and `preload`.

## Fix

Add the header in `vercel.json` at the project root:

```json
{
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        {
          "key": "Strict-Transport-Security",
          "value": "max-age=31536000; includeSubDomains; preload"
        }
      ]
    }
  ]
}
```

Deploy. The header applies on the next deployment.

## Verify

```bash
curl -sI https://your-domain.example | grep -i strict-transport-security
# strict-transport-security: max-age=31536000; includeSubDomains; preload
```

Re-scan in Prism — `security.hsts` should pass.

Once you've verified `max-age=31536000; includeSubDomains; preload` is live, submit your domain to the [HSTS preload list](https://hstspreload.org/) for the strongest protection.
