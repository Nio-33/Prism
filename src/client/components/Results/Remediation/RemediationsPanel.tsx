import { useMemo, type ReactNode } from 'react';
import styled from '@emotion/styled';

import colors from 'client/styles/colors';
import Heading from 'client/components/Form/Heading';
import { Card } from 'client/components/Form/Card';
import ResultsMasonryGrid from 'client/components/misc/ResultsMasonryGrid';
import RemediationCard from 'client/components/Results/Remediation/RemediationCard';
import { getActiveRemediations } from 'client/remediations/registry';
import type { JobsState } from 'client/jobs/types';

const Wrapper = styled.section`
  width: 95vw;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
`;

const SectionHeader = styled.div`
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  padding: 0 0.25rem;
  h2 {
    margin: 0;
    font-size: 1.25rem;
  }
  .count {
    color: ${colors.textColorSecondary};
    font-size: 0.95rem;
  }
  .hint {
    margin-left: auto;
    color: ${colors.textColorSecondary};
    font-size: 0.8rem;
  }
`;

interface Props {
  jobsState: JobsState;
}

// Top-level grid of active remediation cards. Sits above the recon masonry so
// users see actionable fixes before they have to scroll into per-check cards.
const RemediationsPanel = ({ jobsState }: Props): ReactNode => {
  const active = useMemo(() => getActiveRemediations(jobsState), [jobsState]);
  if (!active.length) return null;

  return (
    <Wrapper>
      <SectionHeader>
        <Heading as="h2" color={colors.primary} align="left">
          Recommended fixes
        </Heading>
        <span className="count">({active.length})</span>
        <span className="hint">Paste any prompt straight into Claude Code, Cursor, or Codex</span>
      </SectionHeader>
      <ResultsMasonryGrid minColWidth={420}>
        {active.map(({ card, observedValue, detectedStack }) => (
          <Card key={card.id}>
            <RemediationCard
              card={card}
              observedValue={observedValue}
              defaultStack={detectedStack}
            />
          </Card>
        ))}
      </ResultsMasonryGrid>
    </Wrapper>
  );
};

export default RemediationsPanel;
