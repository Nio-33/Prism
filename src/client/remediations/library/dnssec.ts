import { stackLabel, type RemediationCard } from '../types';

const dnssec: RemediationCard = {
  id: 'dnssec',
  title: 'DNSSEC not enabled',
  severity: 'medium',
  category: 'security',
  recheckJobIds: ['dnssec'],

  whatsBroken: ({ domain }) =>
    `No DNSKEY / DS records found for ${domain}. The DNS responses for your domain are unsigned, which means a resolver between your users and your authoritative nameservers cannot detect spoofing or cache poisoning.`,

  whyItMatters:
    'DNSSEC adds a cryptographic signature chain from the root zone down to your domain. Without it, a man-in-the-middle (compromised public Wi-Fi, hostile ISP, poisoned recursive resolver) can return forged DNS answers — pointing your users to a phishing server while the browser address bar still reads your domain. DNSSEC blocks that class of attack. It also unlocks DANE / SMTP-DANE for stronger TLS pinning on mail.',

  stackPickerLabel: 'Where is your DOMAIN registered? (DS records live at the registrar)',

  variants: {
    namecheap: {
      steps: [
        'Sign in to NameCheap and open your Domain List.',
        'Click Manage on the domain, then open the Advanced DNS tab.',
        'Scroll to the DNSSEC section and toggle it on. If you use NameCheap BasicDNS for nameservers (the default), NameCheap signs the zone AND publishes the DS record upstream in one step — no further action needed.',
        'If you use a different DNS host (Cloudflare, Route 53, etc.), enable DNSSEC there first to get a DS record (Key Tag, Algorithm, Digest Type, Digest), then paste those four values into NameCheap → Advanced DNS → DNSSEC → Add DS Record.',
        'Wait 24–48 hours for the parent zone to publish your DS. Verify with the dig command below.',
      ],
      copyable: {
        label: 'NameCheap location',
        value:
          'Dashboard → Domain List → Manage → Advanced DNS → DNSSEC\n' +
          '(If cross-vendor: paste the DS values from your DNS host here)',
      },
    },

    cloudflare: {
      steps: [
        'Sign in to Cloudflare and select your zone.',
        'Open DNS → Settings → DNSSEC → Enable DNSSEC. Cloudflare generates the DNSKEY and starts signing the zone within a few minutes.',
        'Cloudflare displays a DS record (Key Tag, Algorithm, Digest Type, Digest, Public Key). Copy these four values.',
        'Open your registrar (NameCheap, GoDaddy, Squarespace, etc.) and paste the DS record into its DNSSEC panel.',
        'If your domain is also registered at Cloudflare Registrar, the DS is published automatically — you can skip step 4.',
        'Wait 24–48 hours. Verify with the dig command below.',
      ],
      copyable: {
        label: 'Cloudflare location',
        value: 'Dashboard → your zone → DNS → Settings → DNSSEC → Enable DNSSEC',
      },
    },

    route53: {
      steps: [
        'Open Route 53 → Hosted zones → your domain.',
        'Click View DNSSEC signing → Enable signing. Route 53 generates a Key-Signing Key (KSK) using AWS KMS.',
        'After signing is active (a few minutes), Route 53 surfaces the DS record values.',
        'If your domain is registered with Route 53 (registrar = AWS), click Establish chain of trust → Route 53 publishes the DS to the registry automatically.',
        'If registered elsewhere, copy the DS values and paste them into your registrar\'s DNSSEC panel manually.',
        'Wait 24–48 hours. Verify with the dig command below.',
      ],
      copyable: {
        label: 'Route 53 location',
        value: 'Console → Route 53 → Hosted zones → your zone → DNSSEC signing → Enable signing',
      },
    },

    generic: {
      steps: [
        'Open your DNS provider\'s dashboard and find their DNSSEC / "Sign zone" option. Enable it. The provider generates a DNSKEY and starts signing your zone.',
        'The provider then surfaces a DS record — typically four values: Key Tag, Algorithm (8 or 13 are common), Digest Type (2 is common), and the Digest hash.',
        'Open your domain registrar separately. Find its DNSSEC panel (sometimes called "Secure DNS" or "Domain Security").',
        'Paste the four DS values from your DNS host into your registrar. Save.',
        'If your DNS host IS your registrar (one vendor), they usually do steps 3–4 in one click — look for an "auto-publish DS" option.',
        'Wait 24–48 hours for the parent zone to pick up the DS. Verify with the dig commands below.',
      ],
      copyable: {
        label: 'DS record fields you\'ll need to copy across vendors',
        value:
          'Key Tag:      (4–5 digit number)\n' +
          'Algorithm:    8 (RSASHA256) or 13 (ECDSAP256SHA256)\n' +
          'Digest Type:  2 (SHA-256)\n' +
          'Digest:       (long hex string)',
      },
    },
  },

  verify: ({ domain }) => ({
    command: `dig DS ${domain} +short && dig DNSKEY ${domain} +short`,
    expect:
      'DS query should return one or more lines (Key Tag, Algorithm, Digest Type, Digest). DNSKEY should return at least one key. Both empty = DNSSEC still not active.',
  }),

  claudePrompt: ({ domain, stack }) =>
    [
      `I want to enable DNSSEC on ${domain}. Prism (a web posture scanner) reports DNSSEC is not currently enabled — neither DNSKEY nor DS records are published.`,
      '',
      `I picked "${stackLabel(stack)}" as my provider. This may be my DNS host, my registrar, or both — please ask me to clarify before assuming.`,
      '',
      'DNSSEC has two sides:',
      '1. The DNS host signs the zone (generates DNSKEY).',
      '2. The registrar publishes the DS record into the parent zone (the chain of trust).',
      '',
      'Walk me through both sides for my setup. If both are at the same vendor, point me to the one-click flow. If they are at different vendors, tell me exactly which DS-record fields to copy from the DNS host into the registrar.',
      '',
      'At the end, output:',
      '  - The two dig commands I should run to verify each side',
      '  - What the output looks like when DNSSEC is fully active',
      '  - How long to wait before re-checking (DS-publication TTL)',
      '',
      'Do not run any commands. Show only the steps I follow and the exact commands I copy.',
    ].join('\n'),
};

export default dnssec;
