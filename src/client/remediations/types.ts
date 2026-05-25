// Schema for Prism remediation cards. Each card is a fix recipe attached to
// one failed check, with per-stack variants and a templated AI-agent prompt
// the user can paste into Claude Code / Cursor / Codex.
//
// StackId is intentionally a free-form string so each card can carry its own
// set of stack options (DMARC/DNSSEC pick a DNS host / registrar; Security.txt
// picks a web host; future header cards pick a hosting platform).

export type StackId = string;

export interface StackOption {
  id: StackId;
  label: string;
}

// Default options used by DNS-related cards (DMARC, DNSSEC, etc.) — what
// vendor manages the zone or holds the registrar relationship.
export const DNS_STACK_OPTIONS: StackOption[] = [
  { id: 'namecheap', label: 'NameCheap' },
  { id: 'cloudflare', label: 'Cloudflare DNS' },
  { id: 'route53', label: 'AWS Route 53' },
  { id: 'generic', label: 'Other / Generic DNS' },
];

// Options for web-host-side cards (Security.txt, header cards, etc.) — where
// the static site / app actually runs.
export const HOST_STACK_OPTIONS: StackOption[] = [
  { id: 'vercel', label: 'Vercel' },
  { id: 'netlify', label: 'Netlify' },
  { id: 'cloudflare-pages', label: 'Cloudflare Pages' },
  { id: 'nginx', label: 'Nginx' },
  { id: 'generic', label: 'Other / Generic' },
];

// Backward-compatible alias — existing imports of STACK_OPTIONS keep working.
export const STACK_OPTIONS = DNS_STACK_OPTIONS;

export const stackLabel = (id: StackId, options: StackOption[] = STACK_OPTIONS): string =>
  options.find((s) => s.id === id)?.label ?? id;

export type Severity = 'critical' | 'high' | 'medium' | 'low';

export type Category = 'security' | 'performance' | 'infrastructure' | 'hygiene' | 'email';

export interface StackVariant {
  steps: string[];
  copyable?: {
    label: string;
    value: string;
  };
}

export interface PromptContext {
  domain: string;
  stack: StackId;
  observedValue?: string;
}

export interface RemediationCard {
  id: string;
  title: string;
  severity: Severity;
  category: Category;
  whatsBroken: (ctx: { domain: string }) => string;
  whyItMatters: string;
  // Override the picker label per card. Default: "How is your DNS hosted?".
  stackPickerLabel?: string;
  // Override the dropdown options per card. Default: DNS_STACK_OPTIONS.
  stackOptions?: StackOption[];
  variants: Record<StackId, StackVariant>;
  verify: (ctx: { domain: string }) => { command: string; expect: string };
  claudePrompt: (ctx: PromptContext) => string;
  // Job ids that the card depends on. Used by the Re-check button to refetch
  // just the analyzers that confirm whether the fix took. Should match the
  // job ids that this card's rule reads from in the registry's detect().
  recheckJobIds: string[];
}
