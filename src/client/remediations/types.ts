// Schema for Prism remediation cards. Each card is a fix recipe attached to
// one failed check, with per-stack variants and a templated AI-agent prompt
// the user can paste into Claude Code / Cursor / Codex.

export type StackId = 'namecheap' | 'cloudflare' | 'route53' | 'generic';

export interface StackOption {
  id: StackId;
  label: string;
}

export const STACK_OPTIONS: StackOption[] = [
  { id: 'namecheap', label: 'NameCheap' },
  { id: 'cloudflare', label: 'Cloudflare DNS' },
  { id: 'route53', label: 'AWS Route 53' },
  { id: 'generic', label: 'Other / Generic DNS' },
];

export const stackLabel = (id: StackId): string =>
  STACK_OPTIONS.find((s) => s.id === id)?.label ?? id;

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
  // Override the picker label per card. Default: "How is your DNS hosted?"
  // DNSSEC and similar two-sided fixes use "Where is your DOMAIN registered?".
  stackPickerLabel?: string;
  variants: Record<StackId, StackVariant>;
  verify: (ctx: { domain: string }) => { command: string; expect: string };
  claudePrompt: (ctx: PromptContext) => string;
}
