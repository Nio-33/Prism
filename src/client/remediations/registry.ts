// Maps the live jobsState produced by useJobs into the set of remediation cards
// Prism should render. A rule's detect() runs against the raw API result for a
// given card id and returns whether that remediation is currently active.
//
// Adding a new remediation = author a card in ./library/, add one rule here.

import type { JobsState } from 'client/jobs/types';
import type { RemediationCard } from './types';
import dmarc from './library/dmarc';

export interface ActiveRemediation {
  card: RemediationCard;
  observedValue?: string;
}

interface Rule {
  card: RemediationCard;
  detect: (jobsState: JobsState) => { active: boolean; observedValue?: string };
}

// Strict v=DMARC1 detection — same regex the analyzer uses.
const hasDmarcRecord = (records: unknown): boolean => {
  if (!Array.isArray(records)) return false;
  return records.some((chunks) => {
    const full = Array.isArray(chunks) ? chunks.join('') : String(chunks);
    return /^v=DMARC1/i.test(full);
  });
};

const rules: Rule[] = [
  {
    card: dmarc,
    detect: (jobsState) => {
      const entry = jobsState['mail-config'];
      if (!entry || entry.state !== 'success') return { active: false };
      const data: any = entry.raw;
      return { active: !hasDmarcRecord(data?.txtRecords) };
    },
  },
];

export const getActiveRemediations = (jobsState: JobsState): ActiveRemediation[] =>
  rules.flatMap((rule) => {
    const result = rule.detect(jobsState);
    return result.active ? [{ card: rule.card, observedValue: result.observedValue }] : [];
  });
