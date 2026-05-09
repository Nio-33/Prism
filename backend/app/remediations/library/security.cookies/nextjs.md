---
check_id: security.cookies
stack: nextjs
severity: medium
last_reviewed: 2026-05-08
---

## What's broken

A `Set-Cookie` your Next.js app emits is missing `Secure`, `HttpOnly`, or `SameSite`.

## Why it matters

- `Secure` — without it, the cookie is sent over HTTP. An attacker on the network can capture the session.
- `HttpOnly` — without it, JavaScript can read the cookie via `document.cookie`. Combined with an XSS bug, the session is exfiltrated.
- `SameSite` — without it (or with `SameSite=None` and no `Secure`), the cookie rides on cross-site requests, enabling CSRF.

## Fix

Next.js exposes a typed cookie API in route handlers and Server Actions. Set the flags at the point you create the cookie.

### Route handlers (App Router)

```typescript
import { cookies } from "next/headers";

export async function POST(req: Request) {
  // ... authenticate ...
  const c = await cookies();
  c.set("session", sessionToken, {
    httpOnly: true,
    secure: true,
    sameSite: "lax",   // or "strict" for stricter; "none" requires secure
    path: "/",
    maxAge: 60 * 60 * 24 * 7,  // 7 days
  });
  return Response.json({ ok: true });
}
```

### Server Actions

Same API:

```typescript
"use server";
import { cookies } from "next/headers";

export async function login(formData: FormData) {
  // ... authenticate ...
  (await cookies()).set("session", sessionToken, {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
  });
}
```

### NextAuth / Auth.js

If you use Auth.js for sessions, the defaults are correct in v5+ — `Secure`, `HttpOnly`, `SameSite=Lax`. If you've customized the cookie options, ensure these three are still set. Custom cookie names need explicit options:

```typescript
import NextAuth from "next-auth";

export const { handlers, auth } = NextAuth({
  cookies: {
    sessionToken: {
      name: "__Secure-next-auth.session-token",
      options: {
        httpOnly: true,
        secure: true,
        sameSite: "lax",
        path: "/",
      },
    },
  },
  // ...
});
```

The `__Secure-` prefix on the cookie name is also a good practice — browsers refuse to set `__Secure-` cookies without the `Secure` flag, so it can't accidentally regress.

### Middleware-level cookie hygiene

If you have legacy code that emits cookies without the framework helpers, you can enforce flags at the edge via middleware:

```typescript
// middleware.ts
export function middleware(request: NextRequest) {
  const response = NextResponse.next();
  // After handlers run, audit Set-Cookie and add flags if missing.
  // (Tricky to do post-hoc; better to fix at the source.)
  return response;
}
```

Better: fix at the source.

## Verify

```bash
curl -sI https://your-domain.example/api/login -X POST | grep -i set-cookie
```

Every Set-Cookie should include `Secure`, `HttpOnly`, and `SameSite=`. Re-scan in Prism.
