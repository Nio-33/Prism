---
check_id: hygiene.sri
stack: generic
severity: low
last_reviewed: 2026-05-08
---

## What's broken

Your page loads external `<script>` tags (from a CDN, third-party widget, etc.) without an `integrity` attribute. If the CDN serving that script is compromised — or if there's a man-in-the-middle on the network — the attacker can replace the script with malicious code and your users execute it with the same trust as your own.

## Why it matters

Subresource Integrity (SRI) makes the browser refuse to execute the script if its content doesn't match a hash you specified at deploy time. The cost is a one-time hash computation per asset, and you re-compute when you upgrade the asset version.

This matters most for scripts you don't fully control: jsDelivr, unpkg, third-party widget vendors, ad/analytics tags. First-party scripts (served from your own origin) don't need SRI — your origin is already the trust boundary.

## Fix

For each external `<script>` tag in your HTML:

```html
<script
  src="https://cdn.example.com/library@1.2.3/dist/library.min.js"
  integrity="sha384-OqmQUx8mKv5h+OjDeUH1n8jHzv7dq3BaRR1uZoQzZWUe6GOl5BdqKxXJ+Ndbsab7"
  crossorigin="anonymous"
></script>
```

Generate the hash from the actual file:

```bash
curl -s https://cdn.example.com/library@1.2.3/dist/library.min.js | \
  openssl dgst -sha384 -binary | openssl base64 -A
```

Prepend `sha384-` to the result and put it in `integrity=`. Always pin the version in the URL — without it, the CDN can serve a new file you didn't hash.

The `crossorigin="anonymous"` attribute is required for browsers to perform integrity checks on cross-origin loads.

### For dynamically-loaded scripts

If you `document.createElement("script")` instead of using a `<script>` tag, set the `integrity` property the same way:

```javascript
const s = document.createElement("script");
s.src = "https://cdn.example.com/library@1.2.3/library.min.js";
s.integrity = "sha384-OqmQUx8mKv5h+OjDeUH1n8jHzv7dq3BaRR1uZoQzZWUe6GOl5BdqKxXJ+Ndbsab7";
s.crossOrigin = "anonymous";
document.head.appendChild(s);
```

## Verify

Reload the page with browser devtools open. The Network tab should show the external scripts loading without errors. If the integrity hash is wrong, you'll see a console error like *"Failed to find a valid digest in the 'integrity' attribute for resource…"*.

Re-scan in Prism — `hygiene.sri` should pass.

## Tooling

- [SRI Hash Generator](https://www.srihash.org/) — paste a URL, get the integrity attribute back.
- Most modern bundlers (webpack, Vite, esbuild) can be configured to emit SRI hashes for production builds automatically.
