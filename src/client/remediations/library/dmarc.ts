import { stackLabel, type RemediationCard } from '../types';

const dmarc: RemediationCard = {
  id: 'dmarc',
  title: 'No DMARC record found',
  severity: 'high',
  category: 'email',
  recheckJobIds: ['mail-config'],

  whatsBroken: ({ domain }) =>
    `No TXT record at _dmarc.${domain}. Anyone can spoof From: someone@${domain} to your users, and your own legitimate mail is more likely to land in spam.`,

  whyItMatters:
    'DMARC tells receiving mail servers what to do with messages that fail SPF or DKIM authentication. Without it, phishers can impersonate your domain freely, and Gmail and Yahoo (which started bouncing unauthenticated bulk mail in February 2024) deliver your own legitimate mail less reliably.',

  variants: {
    namecheap: {
      steps: [
        'Sign in to NameCheap and open the Domain List for your domain.',
        'Click Manage, then open the Advanced DNS tab.',
        'Click Add New Record and choose TXT Record.',
        'Use the Host and Value below. Save. Propagation usually completes within a few minutes.',
        'Start at p=none (monitor-only). After two weeks of clean aggregate reports, tighten to p=quarantine, then p=reject.',
      ],
      copyable: {
        label: 'NameCheap TXT record',
        value:
          'Host:  _dmarc\n' +
          'Type:  TXT Record\n' +
          'Value: v=DMARC1; p=none; rua=mailto:you@yourdomain.com',
      },
    },

    cloudflare: {
      steps: [
        'Sign in to Cloudflare and select the zone for your domain.',
        'Open DNS, then click Add record.',
        'Type: TXT. Name: _dmarc. Content: the value below.',
        'Save. Cloudflare DNS propagates within seconds.',
        'Start at p=none (monitor-only). Tighten to p=quarantine then p=reject once aggregate reports look clean.',
      ],
      copyable: {
        label: 'Cloudflare TXT record',
        value:
          'Name:    _dmarc\n' +
          'Type:    TXT\n' +
          'Content: v=DMARC1; p=none; rua=mailto:you@yourdomain.com',
      },
    },

    route53: {
      steps: [
        'Open Route 53, then Hosted zones, then your domain.',
        'Click Create record. Record name: _dmarc. Record type: TXT.',
        'Paste the value below into the Value box. Quotes are required.',
        'TTL 300. Routing policy: Simple. Click Create records.',
        'Start at p=none. Tighten to p=quarantine then p=reject after monitoring.',
      ],
      copyable: {
        label: 'Route 53 TXT value',
        value: '"v=DMARC1; p=none; rua=mailto:you@yourdomain.com"',
      },
    },

    generic: {
      steps: [
        "Open your DNS provider's dashboard for your domain.",
        'Add a new TXT record at _dmarc (host/name field).',
        'Set the value to the line below.',
        'Save and wait for propagation, typically a few minutes to an hour depending on TTL.',
        'Start at p=none (monitor-only). Move to p=quarantine then p=reject once aggregate reports confirm only legitimate senders.',
      ],
      copyable: {
        label: 'TXT record value',
        value: 'v=DMARC1; p=none; rua=mailto:you@yourdomain.com',
      },
    },
  },

  verify: ({ domain }) => ({
    command: `dig TXT _dmarc.${domain} +short`,
    expect: 'Should return a string starting with "v=DMARC1".',
  }),

  claudePrompt: ({ domain, stack, observedValue }) =>
    [
      `I run ${domain}. Prism (a web posture scanner) detected no DMARC record at _dmarc.${domain}.`,
      '',
      `Current observed value at _dmarc.${domain}: ${observedValue || '(none — record does not exist)'}.`,
      `My DNS is hosted at: ${stackLabel(stack)}.`,
      '',
      `Walk me through adding a DMARC TXT record at _dmarc.${domain}. Start me at p=none so I monitor before enforcing. Use a placeholder rua mailbox I can swap for my real reporting address.`,
      '',
      'Output exactly:',
      '1. The literal Host/Name, Type, and Value strings I paste into my DNS provider.',
      '2. The dig command to verify propagation.',
      '3. The follow-up record I should publish in two weeks to move from p=none to p=quarantine.',
      '',
      'Do not run any commands. Show only the strings I copy.',
    ].join('\n'),
};

export default dmarc;
