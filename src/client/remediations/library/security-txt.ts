import { HOST_STACK_OPTIONS, stackLabel, type RemediationCard } from '../types';

const securityTxt: RemediationCard = {
  id: 'security-txt',
  title: 'No security.txt published',
  severity: 'low',
  category: 'hygiene',
  recheckJobIds: ['security-txt'],

  whatsBroken: ({ domain }) =>
    `No file at https://${domain}/.well-known/security.txt. Security researchers who find a vulnerability in your site have no obvious way to report it — they either guess at an email address, file a public GitHub issue, or move on.`,

  whyItMatters:
    'security.txt (RFC 9116) is the standard contact-disclosure file for security issues. It tells researchers exactly where to send vulnerability reports, with optional PGP keys and a stated policy. Most bug bounty researchers, automated security tools, and white-hat scanners check this file first. It costs nothing to publish and removes ambiguity from the disclosure process.',

  stackPickerLabel: 'Where is your site hosted?',
  stackOptions: HOST_STACK_OPTIONS,

  variants: {
    vercel: {
      steps: [
        'In your Next.js / static project, create the file at `public/.well-known/security.txt`.',
        'Paste the content below. Replace the Contact email and Expires date.',
        'The Expires field is mandatory — pick a date 6–12 months out and refresh it before then.',
        'Commit and deploy. Vercel automatically serves files from `public/` at the matching URL path.',
        'Verify by visiting https://yourdomain/.well-known/security.txt — you should see the file content.',
      ],
      copyable: {
        label: 'public/.well-known/security.txt',
        value:
          'Contact: mailto:security@yourdomain.com\n' +
          'Expires: 2027-01-01T00:00:00.000Z\n' +
          'Preferred-Languages: en\n' +
          'Canonical: https://yourdomain.com/.well-known/security.txt',
      },
    },

    netlify: {
      steps: [
        'Create the file at `public/.well-known/security.txt` (or `static/.well-known/security.txt` if you use a static-site generator that publishes from `static/`).',
        'Paste the content below. Replace the Contact email and Expires date.',
        'Commit and push. Netlify serves anything in your publish directory verbatim.',
        'If Netlify rewrites swallow the request, add an entry to `_redirects` excluding `/.well-known/*`.',
        'Verify by visiting https://yourdomain/.well-known/security.txt.',
      ],
      copyable: {
        label: 'public/.well-known/security.txt',
        value:
          'Contact: mailto:security@yourdomain.com\n' +
          'Expires: 2027-01-01T00:00:00.000Z\n' +
          'Preferred-Languages: en\n' +
          'Canonical: https://yourdomain.com/.well-known/security.txt',
      },
    },

    'cloudflare-pages': {
      steps: [
        'Create `public/.well-known/security.txt` (or the equivalent static directory for your framework — `static/` for SvelteKit, `assets/` for some setups).',
        'Paste the content below. Replace the Contact email and Expires date.',
        'Commit and deploy. Cloudflare Pages serves your static directory directly.',
        'Verify by visiting https://yourdomain/.well-known/security.txt.',
      ],
      copyable: {
        label: 'public/.well-known/security.txt',
        value:
          'Contact: mailto:security@yourdomain.com\n' +
          'Expires: 2027-01-01T00:00:00.000Z\n' +
          'Preferred-Languages: en\n' +
          'Canonical: https://yourdomain.com/.well-known/security.txt',
      },
    },

    nginx: {
      steps: [
        'Create the file at `/var/www/yourdomain/.well-known/security.txt` (or wherever your `root` directive points).',
        'Paste the content below. Replace the Contact email and Expires date.',
        'Confirm your Nginx server block has no `location /.well-known/` rule that blocks or rewrites the path (some Certbot configs do).',
        'Reload Nginx: `sudo nginx -t && sudo systemctl reload nginx`.',
        'Verify with `curl https://yourdomain/.well-known/security.txt`.',
      ],
      copyable: {
        label: '/var/www/yourdomain/.well-known/security.txt',
        value:
          'Contact: mailto:security@yourdomain.com\n' +
          'Expires: 2027-01-01T00:00:00.000Z\n' +
          'Preferred-Languages: en\n' +
          'Canonical: https://yourdomain.com/.well-known/security.txt',
      },
    },

    generic: {
      steps: [
        'Place the file content below at the path `/.well-known/security.txt` on your domain. The exact location on disk depends on your stack — usually a `public/`, `static/`, or `www/` directory.',
        'Replace the Contact email with a real address. Replace the Expires date with one 6–12 months in the future. Both fields are mandatory under RFC 9116.',
        'If your server rewrites or strips dot-prefixed paths, exempt `/.well-known/*` from those rewrites.',
        'Deploy. Verify with `curl https://yourdomain/.well-known/security.txt`.',
      ],
      copyable: {
        label: 'security.txt content (RFC 9116)',
        value:
          'Contact: mailto:security@yourdomain.com\n' +
          'Expires: 2027-01-01T00:00:00.000Z\n' +
          'Preferred-Languages: en\n' +
          'Canonical: https://yourdomain.com/.well-known/security.txt',
      },
    },
  },

  verify: ({ domain }) => ({
    command: `curl -sI https://${domain}/.well-known/security.txt | head -1`,
    expect:
      'Should return "HTTP/1.1 200" or "HTTP/2 200". 404 means the file is missing or not being served from that path.',
  }),

  claudePrompt: ({ domain, stack }) =>
    [
      `I want to publish a security.txt file (RFC 9116) at https://${domain}/.well-known/security.txt. Prism reports this file is currently missing.`,
      '',
      `My site is hosted on ${stackLabel(stack, HOST_STACK_OPTIONS)}.`,
      '',
      `Output exactly:`,
      `1. The exact file path I should create in my repo (relative to project root).`,
      `2. The contents of the file, with my real contact email and an Expires date 12 months from today.`,
      `3. Any framework-specific config I need to ensure the .well-known path is served (Vercel rewrites, Netlify _redirects, Nginx location block — whatever applies to my stack).`,
      `4. The curl command I should run to verify the file is live after deploy.`,
      '',
      'Do not run any commands. Show only the file content and any config changes I need to make.',
    ].join('\n'),
};

export default securityTxt;
