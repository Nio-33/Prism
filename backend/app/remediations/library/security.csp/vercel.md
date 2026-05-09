---
check_id: security.csp
stack: vercel
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Your Vercel-deployed site has no Content-Security-Policy, has one with `'unsafe-inline'` / `'unsafe-eval'`, or has CSP only in report-only mode.

## Why it matters

CSP is the strongest XSS mitigation in 2026. `'unsafe-inline'` defeats most of the protection — that's the directive XSS payloads exploit.

## Fix

Two paths depending on whether your app is dynamic (App Router, Pages Router with SSR) or static export.

### Dynamic Next.js (recommended): nonce-based CSP via middleware

Add `middleware.ts` at the project root:

```typescript
import { NextResponse, type NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
  const csp = `
    default-src 'self';
    script-src 'self' 'nonce-${nonce}' 'strict-dynamic';
    style-src 'self' 'nonce-${nonce}';
    img-src 'self' blob: data:;
    font-src 'self';
    object-src 'none';
    base-uri 'self';
    frame-ancestors 'none';
    form-action 'self';
    upgrade-insecure-requests;
  `.replace(/\s{2,}/g, " ").trim();

  const requestHeaders = new Headers(request.headers);
  requestHeaders.set("x-nonce", nonce);
  requestHeaders.set("Content-Security-Policy", csp);

  const response = NextResponse.next({ request: { headers: requestHeaders } });
  response.headers.set("Content-Security-Policy", csp);
  return response;
}

export const config = {
  matcher: [{ source: "/((?!_next/static|_next/image|favicon.ico).*)" }],
};
```

In your layout/pages, read the nonce from headers and apply it to inline scripts:

```typescript
import { headers } from "next/headers";

export default async function RootLayout({ children }) {
  const nonce = (await headers()).get("x-nonce");
  return (
    <html>
      <body>
        <Script src="/some-script.js" nonce={nonce ?? undefined} strategy="afterInteractive" />
        {children}
      </body>
    </html>
  );
}
```

### Static export / no per-request rendering

Use `vercel.json` with a nonce-free CSP:

```json
{
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        {
          "key": "Content-Security-Policy",
          "value": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        }
      ]
    }
  ]
}
```

Refactor any inline `<script>` tags into external `.js` files served from your origin.

### Roll-out: report-only first

Set `Content-Security-Policy-Report-Only` first with a `report-uri` directive, watch reports for a week, then switch to enforcing once reports go quiet.

## Verify

```bash
curl -sI https://your-domain.example | grep -i content-security-policy
```

Check the browser devtools console after reload — no CSP violation errors. Re-scan in Prism.
