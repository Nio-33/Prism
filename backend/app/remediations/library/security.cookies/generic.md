---
check_id: security.cookies
stack: generic
severity: medium
last_reviewed: 2026-05-08
---

## What's broken

One or more `Set-Cookie` headers are missing the `Secure`, `HttpOnly`, or `SameSite` flag.

## Why it matters

- **`Secure`** — without this, the cookie is sent over HTTP too. An attacker on a hostile network can capture the session.
- **`HttpOnly`** — without this, JavaScript can read the cookie via `document.cookie`. Combined with an XSS bug, the session is exfiltrated.
- **`SameSite`** — without this (or with `SameSite=None` and no `Secure`), the cookie rides on cross-site requests, enabling CSRF.

## Fix

Set the flags at the point you create the cookie. Pseudo-code:

```
Set-Cookie: sid=abc123; Path=/; Secure; HttpOnly; SameSite=Lax
```

For session cookies that need to be sent in cross-site contexts (third-party iframes, payment redirects), use `SameSite=None; Secure` (note: `None` *requires* `Secure`):

```
Set-Cookie: sid=abc123; Path=/; Secure; HttpOnly; SameSite=None
```

### Per-stack snippets

**Express / Node.js:**
```javascript
res.cookie("sid", value, {
  secure: true,
  httpOnly: true,
  sameSite: "lax",
});
```

**FastAPI:**
```python
response.set_cookie("sid", value, secure=True, httponly=True, samesite="lax")
```

**Next.js (route handler):**
```typescript
import { cookies } from "next/headers";
cookies().set("sid", value, {
  secure: true,
  httpOnly: true,
  sameSite: "lax",
  path: "/",
});
```

**Rails:**
```ruby
cookies[:sid] = { value: ..., secure: true, httponly: true, same_site: :lax }
```

## Verify

```bash
curl -sI https://your-domain.example | grep -i set-cookie
```

Every Set-Cookie line in the output should contain `Secure`, `HttpOnly`, and `SameSite=` (with a real value: `Strict`, `Lax`, or `None`+`Secure`). Re-scan in Prism.
