---
check_id: security.content_type_options
stack: generic
severity: low
last_reviewed: 2026-05-08
---

## What's broken

Your responses do not include `X-Content-Type-Options: nosniff`.

## Why it matters

Without `nosniff`, browsers may try to "sniff" the content type by looking at the bytes — and decide a response declared as `text/plain` is actually HTML or JavaScript. Combined with file upload functionality, that's a path to stored XSS via attacker-controlled "text" files.

## Fix

Set the header on every response:

```
X-Content-Type-Options: nosniff
```

There are no parameters and no downsides — set it everywhere unconditionally.

**Vercel** (`vercel.json`):
```json
{
  "headers": [
    { "source": "/(.*)", "headers": [
      { "key": "X-Content-Type-Options", "value": "nosniff" }
    ]}
  ]
}
```

**Nginx**:
```nginx
add_header X-Content-Type-Options "nosniff" always;
```

**Express middleware**:
```javascript
app.use((req, res, next) => {
  res.setHeader("X-Content-Type-Options", "nosniff");
  next();
});
```

## Verify

```bash
curl -sI https://your-domain.example | grep -i x-content-type-options
# x-content-type-options: nosniff
```

Re-scan in Prism.
