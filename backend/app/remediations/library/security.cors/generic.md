---
check_id: security.cors
stack: generic
severity: high
last_reviewed: 2026-05-08
---

## What's broken

Your responses include `Access-Control-Allow-Origin` set to `*` *together with* `Access-Control-Allow-Credentials: true`, OR they reflect arbitrary `Origin` request headers without an allowlist.

## Why it matters

The `*` + `credentials: true` combination is so dangerous that browsers refuse to honor it — but a misconfigured server returning it signals broken CORS thinking that often shows up elsewhere as actual CSRF-able endpoints. The more common real-world bug is reflecting any `Origin` header into `Access-Control-Allow-Origin` with credentials enabled, which lets any attacker site perform credentialed cross-origin requests against you.

## Fix

Pick one model and stick to it:

### Model 1: public API, no credentials

For genuinely public APIs (no cookies, no auth headers carrying user identity):

```
Access-Control-Allow-Origin: *
# do NOT set Access-Control-Allow-Credentials at all
```

### Model 2: credentialed API, allowlist of origins

For APIs that read auth from cookies or Authorization headers:

```
# Maintain a constant allowlist (not Origin-reflecting):
Access-Control-Allow-Origin: https://app.example.com
Access-Control-Allow-Credentials: true
Vary: Origin
```

If you have multiple legitimate origins, check the request `Origin` against an allowlist in your app and *only then* echo it back. Never reflect blindly.

### Per-stack snippets

**Express:**
```javascript
const cors = require("cors");
app.use(cors({
  origin: ["https://app.example.com", "https://admin.example.com"],
  credentials: true,
}));
```

**FastAPI:**
```python
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
  CORSMiddleware,
  allow_origins=["https://app.example.com"],
  allow_credentials=True,
  allow_methods=["GET", "POST"],
)
```

**Nginx (proxy with credentials):**
```nginx
add_header Access-Control-Allow-Origin "https://app.example.com" always;
add_header Access-Control-Allow-Credentials "true" always;
add_header Vary "Origin" always;
```

## Verify

```bash
# Public API check (should NOT have ACAC):
curl -sI -H "Origin: https://attacker.example" https://your-api.example | grep -i access-control

# Credentialed API check (should ONLY return ACAO for allowlisted origin):
curl -sI -H "Origin: https://attacker.example" https://your-api.example | grep -i access-control-allow-origin
# (no header → good)

curl -sI -H "Origin: https://app.example.com" https://your-api.example | grep -i access-control-allow-origin
# access-control-allow-origin: https://app.example.com → good
```

Re-scan in Prism.
