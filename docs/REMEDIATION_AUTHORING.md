# Authoring remediation cards

Cards live as Markdown files in `backend/app/remediations/library/<check_id>/<stack>.md`.

## Frontmatter

Every card starts with YAML-ish frontmatter:

```markdown
---
check_id: security.hsts
stack: vercel
severity: high
last_reviewed: 2026-05-08
---
```

Fields:

- `check_id` — must match the `BaseCheck.id` of the check this card remediates.
- `stack` — the deployment target. The library uses these names: `vercel`, `netlify`, `cloudflare`, `nginx`, `apache`, `caddy`, `aws-cloudfront`, plus `generic` for the always-applicable fallback.
- `severity` — copy of the check's severity. Used for sort ordering in the UI.
- `last_reviewed` — ISO date the card was last verified. Anything > 12 months old is considered stale and gets a UI badge.

## Body sections

Use these four h2 headers, in this order:

```markdown
## What's broken

[One paragraph. Describe what Prism observed and what's missing or wrong.]

## Why it matters

[One paragraph. Why does this finding matter? What's the user-facing or
security-facing consequence of leaving it?]

## Fix

[The copy-pasteable config. Include enough surrounding context that the user
knows where it goes (e.g. "in the HTTPS server block of your nginx.conf").
Use fenced code blocks with the right language hint.]

## Verify

[A `curl` one-liner or browser-devtools step that lets the user confirm the
fix worked. End with a sentence like "Re-scan in Prism — `<check.id>` should
pass."]
```

## Voice

Cards read like an engineer wrote them for an engineer, because that's the
audience. No marketing fluff, no fear-mongering. Be specific about which
config file, which directive, which version.

## Stack fallback

The `/api/remediations/{check_id}?stack=<stack>` endpoint resolves cards in
this order: stack-specific → `generic` → 404. So you don't need to write a
card for every stack — `generic` is fine when the fix is the same everywhere.

## Adding a new stack

1. Pick a short slug (lowercase, hyphenated): `vercel`, `aws-cloudfront`, etc.
2. Write `backend/app/remediations/library/<check_id>/<stack>.md`.
3. Submit a PR. There's no DB seed — the file is read at request time.

## Reviewing existing cards

Cards rot. CDN config syntax changes, hosting providers add new APIs, new
threats emerge. The `last_reviewed` field is the signal. Refreshing a stale
card is welcome and counts as a meaningful contribution.
