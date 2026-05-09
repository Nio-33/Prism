---
check_id: security.dns
stack: generic
severity: medium
last_reviewed: 2026-05-08
---

## What's broken

One or more of SPF, DMARC, DNSSEC, or CAA records is missing for your domain.

## Why it matters

These four records control three different threat surfaces at the DNS layer:

- **SPF + DMARC** prevent spammers from spoofing your domain in From: addresses. Without them, attackers can send mail that *looks* like it's from `you@example.com` and your customers will see it pass cursory authentication.
- **DNSSEC** signs your zone so resolvers can verify the answers came from you and weren't tampered with mid-flight.
- **CAA** restricts which Certificate Authorities can issue certificates for your domain. Without CAA, *any* CA in the world's trust store can issue a cert for you (Let's Encrypt has had bugs that issued certs without authorization before).

## Fix

These are records on your authoritative DNS — Cloudflare, Route 53, Namecheap, your registrar's panel, or whoever you point your nameservers to.

### SPF (TXT at apex)

```
example.com.   IN TXT   "v=spf1 include:_spf.google.com include:mailgun.org -all"
```

Adapt to whichever email senders you use (Google Workspace, Mailgun, SendGrid, Resend, etc.). The `-all` at the end is "hard fail anything else" — strongest. Use `~all` (soft fail) only if you're not sure you've enumerated every sender.

### DMARC (TXT at `_dmarc.<apex>`)

Start in monitoring mode:

```
_dmarc.example.com.   IN TXT   "v=DMARC1; p=none; rua=mailto:dmarc-reports@example.com"
```

Watch the aggregate reports for 2–4 weeks. Identify legitimate senders that aren't covered by SPF/DKIM. Fix those. Then ratchet the policy:

```
"v=DMARC1; p=quarantine; rua=mailto:dmarc-reports@example.com"
```

…then to `p=reject` once you're confident.

### DNSSEC

Enable in your DNS provider's panel. For Cloudflare: **DNS** → **Settings** → **DNSSEC** → **Enable DNSSEC**, then copy the DS record into your registrar.

### CAA (CAA at apex)

```
example.com.   IN CAA   0 issue "letsencrypt.org"
example.com.   IN CAA   0 issuewild ";"
example.com.   IN CAA   0 iodef "mailto:security@example.com"
```

Replace `letsencrypt.org` with whichever CA you use (Let's Encrypt, DigiCert, Sectigo, etc.). The `issuewild ";"` line refuses *all* wildcard issuance — relax to `issuewild "letsencrypt.org"` if you actually use wildcards.

## Verify

```bash
dig +short TXT example.com         # SPF
dig +short TXT _dmarc.example.com  # DMARC
dig +short DNSKEY example.com      # DNSSEC (should return key data)
dig +short CAA example.com         # CAA
```

Re-scan in Prism.
