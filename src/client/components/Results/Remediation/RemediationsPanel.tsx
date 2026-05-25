import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import styled from '@emotion/styled';

import colors from 'client/styles/colors';
import Heading from 'client/components/Form/Heading';
import { Card } from 'client/components/Form/Card';
import ResultsMasonryGrid from 'client/components/misc/ResultsMasonryGrid';
import RemediationCard from 'client/components/Results/Remediation/RemediationCard';
import { getActiveRemediations, type ActiveRemediation } from 'client/remediations/registry';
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
  retry: (cardId: string) => void;
}

// Top-level grid of active remediation cards. Sits above the recon masonry so
// users see actionable fixes before they have to scroll into per-check cards.
const RemediationsPanel = ({ jobsState, retry }: Props): ReactNode => {
  const active = useMemo(() => getActiveRemediations(jobsState), [jobsState]);

  // Snapshot of last-seen active cards so we can keep a card mounted while its
  // recheckJobIds are mid-reload. Without this, clicking Re-check would flip
  // the underlying job to 'loading' and the rule would return active:false,
  // unmounting the card the moment the user clicks the button.
  const snapshotsRef = useRef<Map<string, ActiveRemediation>>(new Map());
  active.forEach((a) => snapshotsRef.current.set(a.card.id, a));

  const [recheckingIds, setRecheckingIds] = useState<Set<string>>(new Set());

  // When a rechecking card's jobs all settle, drop it from the rechecking set.
  // If the card is no longer active after the recheck, evict its snapshot too
  // (the resolved case — card disappears).
  useEffect(() => {
    if (recheckingIds.size === 0) return;
    const stillLoading = new Set<string>();
    const settled: string[] = [];
    for (const id of recheckingIds) {
      const snap = snapshotsRef.current.get(id);
      if (!snap) continue;
      const anyLoading = snap.card.recheckJobIds.some(
        (jid) => jobsState[jid]?.state === 'loading',
      );
      if (anyLoading) stillLoading.add(id);
      else settled.push(id);
    }
    if (settled.length === 0) return;
    const currentActiveIds = new Set(active.map((a) => a.card.id));
    for (const id of settled) {
      if (!currentActiveIds.has(id)) snapshotsRef.current.delete(id);
    }
    setRecheckingIds(stillLoading);
  }, [jobsState, active, recheckingIds]);

  const onRecheck = useCallback(
    (cardId: string) => {
      const card = snapshotsRef.current.get(cardId)?.card;
      if (!card) return;
      card.recheckJobIds.forEach((jid) => retry(jid));
      setRecheckingIds((prev) => {
        if (prev.has(cardId)) return prev;
        const next = new Set(prev);
        next.add(cardId);
        return next;
      });
    },
    [retry],
  );

  // Render union of currently-active cards + any in-flight rechecks, using the
  // snapshot for cards whose data has temporarily flipped to 'loading'.
  const renderedIds = new Set<string>([
    ...active.map((a) => a.card.id),
    ...Array.from(recheckingIds),
  ]);
  const toRender: ActiveRemediation[] = [];
  for (const id of renderedIds) {
    const snap = snapshotsRef.current.get(id);
    if (snap) toRender.push(snap);
  }

  if (toRender.length === 0) return null;

  return (
    <Wrapper>
      <SectionHeader>
        <Heading as="h2" color={colors.primary} align="left">
          Recommended fixes
        </Heading>
        <span className="count">({toRender.length})</span>
        <span className="hint">Paste any prompt straight into Claude Code, Cursor, or Codex</span>
      </SectionHeader>
      <ResultsMasonryGrid minColWidth={420}>
        {toRender.map(({ card, observedValue, detectedStack }) => (
          <Card key={card.id}>
            <RemediationCard
              card={card}
              observedValue={observedValue}
              defaultStack={detectedStack}
              isRechecking={recheckingIds.has(card.id)}
              onRecheck={() => onRecheck(card.id)}
            />
          </Card>
        ))}
      </ResultsMasonryGrid>
    </Wrapper>
  );
};

export default RemediationsPanel;
