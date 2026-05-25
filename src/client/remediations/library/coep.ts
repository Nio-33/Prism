import { HOST_STACK_OPTIONS, stackLabel, type RemediationCard } from '../types';

const coep: RemediationCard = {
  id: 'coep',
  title: 'Cross-Origin-Embedder-Policy not set',
  severity: 'low',
  category: 'security',
  recheckJobIds: ['http-security'],

  whatsBroken: ({ domain }) =>
    `Responses from https://${domain} do not include a Cross-Origin-Embedder-Policy (COEP) header. Without COEP, your page cannot enter a "cross-origin isolated" state, which is a prerequisite for SharedArrayBuffer, high-resolution timers, and a stricter Spectre defense posture.`,

  whyItMatters:
    'COEP is the third of the three "cross-origin isolation" headers (the others — COOP and CORP — are already set on this domain per Prism\'s scan). Together they unlock SharedArrayBuffer, prevent your context from being used as a Spectre side-channel, and harden cross-origin embed handling. Most modern web apps benefit from cross-origin isolation; the trade-off is that any third-party embed (iframe, image, font, script) without a Cross-Origin-Resource-Policy or CORS opt-in will be blocked. Use "credentialless" instead of "require-corp" to keep most existing embeds working while still gaining the isolation benefit.',

  stackPickerLabel: 'Where is your site hosted?',
  stackOptions: HOST_STACK_OPTIONS,

  variants: {
    vercel: {
      steps: [
        "If your project is Next.js, edit `next.config.js` (recommended — the headers stay in code review). Otherwise add `vercel.json` at the repo root.",
        'Paste the headers config below into `next.config.js` (or the JSON form into `vercel.json`).',
        'Use "credentialless" as the value, not "require-corp", unless you control every embed on the page. credentialless allows cross-origin resources without sending credentials — most analytics, fonts, and iframes still work.',
        'Commit and deploy. Vercel applies the headers at the edge.',
        'Verify with `curl -sI https://yourdomain | grep -i cross-origin-embedder`.',
      ],
      copyable: {
        label: 'next.config.js (preferred)',
        value:
          'module.exports = {\n' +
          '  async headers() {\n' +
          '    return [\n' +
          '      {\n' +
          '        source: "/(.*)",\n' +
          '        headers: [\n' +
          '          { key: "Cross-Origin-Embedder-Policy", value: "credentialless" },\n' +
          '        ],\n' +
          '      },\n' +
          '    ];\n' +
          '  },\n' +
          '};\n' +
          '\n' +
          '// --- OR, for non-Next.js Vercel projects, vercel.json: ---\n' +
          '// {\n' +
          '//   "headers": [\n' +
          '//     {\n' +
          '//       "source": "/(.*)",\n' +
          '//       "headers": [\n' +
          '//         { "key": "Cross-Origin-Embedder-Policy", "value": "credentialless" }\n' +
          '//       ]\n' +
          '//     }\n' +
          '//   ]\n' +
          '// }',
      },
    },

    netlify: {
      steps: [
        'Create or edit `public/_headers` (gets copied verbatim into the publish directory).',
        'Append the block below. The path `/*` applies it to every response.',
        'Use "credentialless" (lenient) over "require-corp" (strict) unless every embed on your site explicitly opts in.',
        'Commit and deploy.',
        'Verify with `curl -sI https://yourdomain | grep -i cross-origin-embedder`.',
      ],
      copyable: {
        label: 'public/_headers',
        value:
          '/*\n' +
          '  Cross-Origin-Embedder-Policy: credentialless\n' +
          '\n' +
          '# --- OR, in netlify.toml at the repo root: ---\n' +
          '# [[headers]]\n' +
          '#   for = "/*"\n' +
          '#   [headers.values]\n' +
          '#     Cross-Origin-Embedder-Policy = "credentialless"',
      },
    },

    'cloudflare-pages': {
      steps: [
        'Create or edit `public/_headers` (Cloudflare Pages uses the same syntax as Netlify).',
        'Append the block below.',
        'Use "credentialless" unless you control every embed on the page.',
        'Commit and deploy.',
        'Verify with `curl -sI https://yourdomain | grep -i cross-origin-embedder`.',
      ],
      copyable: {
        label: 'public/_headers',
        value:
          '/*\n' +
          '  Cross-Origin-Embedder-Policy: credentialless',
      },
    },

    nginx: {
      steps: [
        'Open your Nginx site config (typically `/etc/nginx/sites-available/yourdomain`).',
        'Inside the `server { ... }` block (or each `location` if you want per-route control), add the `add_header` line below.',
        'The `always` flag is important — without it, Nginx skips the header on error responses (4xx / 5xx) which is when you most want it.',
        'Reload: `sudo nginx -t && sudo systemctl reload nginx`.',
        'Verify with `curl -sI https://yourdomain | grep -i cross-origin-embedder`.',
      ],
      copyable: {
        label: 'server block addition',
        value: 'add_header Cross-Origin-Embedder-Policy "credentialless" always;',
      },
    },

    generic: {
      steps: [
        'Configure your web server / framework to send the response header below on every page response.',
        'Use the value "credentialless" — it gives you cross-origin isolation without breaking most third-party embeds.',
        '"require-corp" is the stricter variant; it blocks any cross-origin resource that does not explicitly opt-in via a Cross-Origin-Resource-Policy header. Only use it if you control every embed on the page.',
        'Deploy and verify with `curl -sI https://yourdomain | grep -i cross-origin-embedder`.',
      ],
      copyable: {
        label: 'Response header',
        value: 'Cross-Origin-Embedder-Policy: credentialless',
      },
    },
  },

  verify: ({ domain }) => ({
    command: `curl -sI https://${domain} | grep -i cross-origin-embedder`,
    expect:
      'Should output a line like "cross-origin-embedder-policy: credentialless". Empty output = header still not present.',
  }),

  claudePrompt: ({ domain, stack }) =>
    [
      `I want to add the Cross-Origin-Embedder-Policy (COEP) header to https://${domain}. Prism reports it is currently missing — the other two cross-origin isolation headers (COOP and CORP) are already set.`,
      '',
      `My site is hosted on ${stackLabel(stack, HOST_STACK_OPTIONS)}.`,
      '',
      'Output exactly:',
      '1. The literal config-file edits I need to make. If my framework is Next.js, prefer modifying `next.config.js`. Otherwise use the host-specific headers file (`vercel.json`, `_headers`, `netlify.toml`, or the equivalent).',
      '2. The recommended value — start with "credentialless" (which is lenient enough to keep most existing third-party embeds working) and note "require-corp" as the stricter alternative.',
      '3. A brief warning about what could break: third-party iframes, embedded videos, analytics widgets, etc. that do not return a Cross-Origin-Resource-Policy header. If you can read my repo, scan it for `<iframe>` tags or known third-party SDK imports and tell me which ones to test manually after deploy.',
      '4. The curl command I should run after deploy to verify the header is present.',
      '',
      'Do not run any commands. Show only the config changes I need to make and the verify command.',
    ].join('\n'),
};

export default coep;
