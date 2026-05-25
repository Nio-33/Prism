// Maps the live jobsState produced by useJobs into the set of remediation cards
// Prism should render. A rule's detect() runs against the raw API result for a
// given card id and returns whether that remediation is currently active, plus
// (optionally) a best-effort stack guess so the picker preselects the right
// option and the AI prompt is grounded in the actual stack.
//
// Adding a new remediation = author a card in ./library/, add one rule here.

import type { JobsState } from 'client/jobs/types';
import type { RemediationCard, StackId } from './types';
import dmarc from './library/dmarc';
import dnssec from './library/dnssec';
import securityTxt from './library/security-txt';
import coep from './library/coep';

export interface ActiveRemediation {
  card: RemediationCard;
  observedValue?: string;
  detectedStack?: StackId;
}

interface Rule {
  card: RemediationCard;
  detect: (jobsState: JobsState) => {
    active: boolean;
    observedValue?: string;
    detectedStack?: StackId;
  };
}

// ----- shared detection helpers -----

// Read a successful job's raw result, or undefined if not ready / errored.
const rawOf = (jobsState: JobsState, jobId: string): any | undefined => {
  const entry = jobsState[jobId];
  return entry && entry.state === 'success' ? entry.raw : undefined;
};

// Strict v=DMARC1 detection — same regex the analyzer uses.
const hasDmarcRecord = (records: unknown): boolean => {
  if (!Array.isArray(records)) return false;
  return records.some((chunks) => {
    const full = Array.isArray(chunks) ? chunks.join('') : String(chunks);
    return /^v=DMARC1/i.test(full);
  });
};

// Map a registrar string from the WHOIS endpoint to a DNS_STACK_OPTIONS id.
const detectRegistrar = (jobsState: JobsState): StackId | undefined => {
  const w = rawOf(jobsState, 'whois');
  const registrar = (w?.registrar || '').toLowerCase();
  if (!registrar) return undefined;
  if (/namecheap/.test(registrar)) return 'namecheap';
  if (/cloudflare/.test(registrar)) return 'cloudflare';
  if (/amazon|aws|route\s*53/.test(registrar)) return 'route53';
  return undefined;
};

// Map nameserver hostnames (from WHOIS or DNS endpoint) to a DNS-host id.
// Falls back to undefined when none of the known patterns match.
const detectDnsHost = (jobsState: JobsState): StackId | undefined => {
  const w = rawOf(jobsState, 'whois');
  const d = rawOf(jobsState, 'dns');
  const candidates: string[] = [];
  if (Array.isArray(w?.nameservers)) candidates.push(...w.nameservers);
  if (Array.isArray(d?.NS)) candidates.push(...d.NS);
  const joined = candidates.join(' ').toLowerCase();
  if (!joined) return undefined;
  if (/registrar-servers\.com/.test(joined)) return 'namecheap';
  if (/cloudflare\.com/.test(joined)) return 'cloudflare';
  if (/awsdns/.test(joined)) return 'route53';
  return undefined;
};

// Identify the actual web host serving the response, primarily from the
// `server` header and known vendor fingerprint headers.
const detectWebHost = (jobsState: JobsState): StackId | undefined => {
  const h = rawOf(jobsState, 'headers');
  if (!h) return undefined;
  const server = (h.server || '').toLowerCase();
  const keys = Object.keys(h).map((k) => k.toLowerCase());
  if (server.includes('vercel') || keys.some((k) => k.startsWith('x-vercel-'))) return 'vercel';
  if (server.includes('netlify') || keys.some((k) => k.startsWith('x-nf-'))) return 'netlify';
  if (server.includes('cloudflare') || keys.includes('cf-ray')) return 'cloudflare-pages';
  if (/nginx/.test(server)) return 'nginx';
  return undefined;
};

// ----- rules -----

const rules: Rule[] = [
  {
    card: dmarc,
    detect: (jobsState) => {
      const data = rawOf(jobsState, 'mail-config');
      if (!data) return { active: false };
      return {
        active: !hasDmarcRecord(data.txtRecords),
        detectedStack: detectDnsHost(jobsState),
      };
    },
  },
  {
    card: dnssec,
    // DNSSEC active when EITHER DNSKEY or DS is missing — same logic as
    // analysis/rules/dnssec.ts so Advisory and remediation agree.
    detect: (jobsState) => {
      const data = rawOf(jobsState, 'dnssec');
      if (!data) return { active: false };
      const dnskey = !!data.DNSKEY?.isFound;
      const ds = !!data.DS?.isFound;
      return {
        active: !(dnskey && ds),
        // DS records live at the registrar — preselect the registrar, not the
        // DNS host. (For NameCheap they're the same vendor; for Cloudflare DNS
        // + NameCheap registrar the user would otherwise see the wrong default.)
        detectedStack: detectRegistrar(jobsState),
      };
    },
  },
  {
    card: securityTxt,
    detect: (jobsState) => {
      const data = rawOf(jobsState, 'security-txt');
      if (!data) return { active: false };
      return {
        active: data.isPresent === false,
        detectedStack: detectWebHost(jobsState),
      };
    },
  },
  {
    card: coep,
    detect: (jobsState) => {
      const data = rawOf(jobsState, 'http-security');
      if (!data) return { active: false };
      // The http-security endpoint returns booleans per header — COEP missing
      // when crossOriginEmbedderPolicy is explicitly false. Skip if other
      // cross-origin isolation headers are also missing — COEP alone won't
      // help if COOP/CORP aren't set, and dedicated cards for those will come.
      const coepMissing = data.crossOriginEmbedderPolicy === false;
      const coopSet = data.crossOriginOpenerPolicy === true;
      const corpSet = data.crossOriginResourcePolicy === true;
      return {
        active: coepMissing && coopSet && corpSet,
        detectedStack: detectWebHost(jobsState),
      };
    },
  },
];

export const getActiveRemediations = (jobsState: JobsState): ActiveRemediation[] =>
  rules.flatMap((rule) => {
    const result = rule.detect(jobsState);
    return result.active
      ? [
          {
            card: rule.card,
            observedValue: result.observedValue,
            detectedStack: result.detectedStack,
          },
        ]
      : [];
  });
