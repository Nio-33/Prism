import { useMemo, useState } from 'react';
import { useParams } from 'react-router-dom';
import styled from '@emotion/styled';
import { toast } from 'react-toastify';

import colors from 'client/styles/colors';
import {
  STACK_OPTIONS,
  type RemediationCard as Card,
  type Severity,
  type StackId,
  type StackOption,
} from 'client/remediations/types';

const SEV_COLOR: Record<Severity, string> = {
  critical: colors.danger,
  high: colors.error,
  medium: colors.warning,
  low: colors.info,
};

const Wrapper = styled.section<{ severityColor: string }>`
  padding: 0.75rem 0.85rem;
  border-radius: 6px;
  border: 1px solid ${(p) => p.severityColor}33;
  background: ${(p) => p.severityColor}0A;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  font-size: 0.85rem;
  line-height: 1.45;

  h4 {
    margin: 0;
    color: ${(p) => p.severityColor};
    font-size: 0.95rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }
  .badge {
    display: inline-block;
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 0.1rem 0.4rem;
    border-radius: 3px;
    background: ${(p) => p.severityColor};
    color: ${colors.backgroundDarker};
  }
  p {
    margin: 0;
    color: ${colors.textColor};
  }
  .label {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: ${colors.textColorSecondary};
    margin: 0.1rem 0 0.25rem;
  }
  ol.steps {
    margin: 0;
    padding-left: 1.2rem;
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
    color: ${colors.textColor};
  }
  select {
    width: 100%;
    background: ${colors.backgroundDarker};
    color: ${colors.textColor};
    border: 1px solid ${colors.neutral};
    border-radius: 4px;
    padding: 0.35rem 0.5rem;
    font-family: inherit;
    font-size: 0.85rem;
  }
  pre.copyable {
    margin: 0;
    padding: 0.55rem 0.7rem;
    background: ${colors.backgroundDarker};
    border-radius: 4px;
    color: ${colors.primary};
    font-size: 0.78rem;
    white-space: pre-wrap;
    word-break: break-word;
    position: relative;
  }
  .copyable-row {
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
  }
  .verify {
    background: ${colors.background};
    border-radius: 4px;
    padding: 0.45rem 0.6rem;
    code {
      color: ${colors.primary};
      font-size: 0.78rem;
      word-break: break-all;
    }
    .expect {
      display: block;
      color: ${colors.textColorSecondary};
      font-size: 0.75rem;
      margin-top: 0.2rem;
    }
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-top: 0.2rem;
  }
  button.copy {
    background: ${colors.background};
    color: ${colors.textColor};
    border: 1px solid ${colors.neutral};
    border-radius: 4px;
    padding: 0.35rem 0.6rem;
    font-family: inherit;
    font-size: 0.78rem;
    cursor: pointer;
    transition: border-color 0.15s ease;
    &:hover,
    &:focus-visible {
      border-color: ${colors.primary};
      outline: none;
    }
    &:disabled {
      opacity: 0.6;
      cursor: progress;
      border-color: ${colors.neutral};
    }
  }
  button.copy.primary {
    background: ${colors.primary};
    color: ${colors.backgroundDarker};
    border-color: ${colors.primary};
    font-weight: 600;
  }
`;

interface Props {
  card: Card;
  domain?: string;
  observedValue?: string;
  // When provided, preselect this stack in the dropdown instead of the first
  // option. The registry's detect() supplies this from the live scan results.
  defaultStack?: StackId;
  // True while the card's recheckJobIds are reloading after the user clicked
  // Re-check — disables the button and swaps in the loading label.
  isRechecking?: boolean;
  // Triggers the panel-level re-check flow for this card. Optional so the
  // card can still render in isolation (storybook, future preview pages).
  onRecheck?: () => void;
}

// Resolve the picker's options + default value for this card. Falls back to
// the DNS_STACK_OPTIONS list and the first option when nothing is overridden.
const resolvePickerState = (
  card: Card,
  defaultStack?: StackId,
): { options: StackOption[]; initial: StackId } => {
  const options = card.stackOptions ?? STACK_OPTIONS;
  const detected = defaultStack && options.find((o) => o.id === defaultStack);
  return { options, initial: detected ? defaultStack! : options[0].id };
};

// Look up the label for a stack id within the card's option list (falls back
// to the id itself if the option was removed or never existed).
const labelFor = (id: StackId, options: StackOption[]): string =>
  options.find((o) => o.id === id)?.label ?? id;

const copy = (text: string, msg: string) => {
  navigator.clipboard
    .writeText(text)
    .then(() => toast.success(msg))
    .catch(() => toast.error('Could not copy to clipboard'));
};

// Strip scheme, port, path, and www. so DNS commands and prompts get a bare host.
const normalizeHostname = (raw: string): string => {
  if (!raw) return '';
  try {
    const withScheme = /^https?:\/\//i.test(raw) ? raw : `https://${raw}`;
    return new URL(withScheme).hostname.replace(/^www\./, '');
  } catch {
    return raw;
  }
};

const RemediationCard = ({
  card,
  domain,
  observedValue,
  defaultStack,
  isRechecking,
  onRecheck,
}: Props): JSX.Element => {
  const params = useParams();
  const resolvedDomain = normalizeHostname(domain || params.urlToScan || '');
  const { options: stackOptions, initial: initialStack } = useMemo(
    () => resolvePickerState(card, defaultStack),
    [card, defaultStack],
  );
  const [stack, setStack] = useState<StackId>(initialStack);

  const variant = card.variants[stack] ?? card.variants['generic'] ?? Object.values(card.variants)[0];
  const sevColor = SEV_COLOR[card.severity];
  const verify = useMemo(
    () => card.verify({ domain: resolvedDomain }),
    [card, resolvedDomain],
  );

  const fixText = useMemo(() => {
    const lines = [
      `${card.title} — ${labelFor(stack, stackOptions)}`,
      '',
      ...variant.steps.map((s, i) => `${i + 1}. ${s}`),
    ];
    if (variant.copyable) {
      lines.push('', variant.copyable.label + ':', variant.copyable.value);
    }
    lines.push('', `Verify: ${verify.command}`, verify.expect);
    return lines.join('\n');
  }, [card, stack, stackOptions, variant, verify]);

  const promptText = useMemo(
    () => card.claudePrompt({ domain: resolvedDomain, stack, observedValue }),
    [card, resolvedDomain, stack, observedValue],
  );

  return (
    <Wrapper severityColor={sevColor}>
      <h4>
        <span className="badge">{card.severity}</span>
        {card.title}
      </h4>

      <p>{card.whatsBroken({ domain: resolvedDomain })}</p>

      <div>
        <div className="label">Why it matters</div>
        <p>{card.whyItMatters}</p>
      </div>

      <div>
        <div className="label">{card.stackPickerLabel ?? 'How is your DNS hosted?'}</div>
        <select
          value={stack}
          onChange={(e) => setStack(e.target.value as StackId)}
          aria-label="Provider"
        >
          {stackOptions.map((opt) => (
            <option key={opt.id} value={opt.id}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      <div>
        <div className="label">Steps</div>
        <ol className="steps">
          {variant.steps.map((step, i) => (
            <li key={i}>{step}</li>
          ))}
        </ol>
      </div>

      {variant.copyable && (
        <div className="copyable-row">
          <div className="label">{variant.copyable.label}</div>
          <pre className="copyable">{variant.copyable.value}</pre>
          <button
            type="button"
            className="copy"
            onClick={() => copy(variant.copyable!.value, 'Record copied')}
          >
            Copy record
          </button>
        </div>
      )}

      <div>
        <div className="label">Verify</div>
        <div className="verify">
          <code>{verify.command}</code>
          <span className="expect">{verify.expect}</span>
        </div>
      </div>

      <div className="actions">
        <button
          type="button"
          className="copy"
          onClick={() => copy(fixText, 'Fix copied as plain text')}
        >
          Copy fix
        </button>
        <button
          type="button"
          className="copy primary"
          onClick={() => copy(promptText, 'Prompt copied — paste into Claude Code')}
        >
          Copy as Claude Code prompt
        </button>
        {onRecheck && (
          <button
            type="button"
            className="copy"
            onClick={onRecheck}
            disabled={isRechecking}
            aria-busy={isRechecking || undefined}
          >
            {isRechecking ? 'Re-checking…' : 'Re-check'}
          </button>
        )}
      </div>
    </Wrapper>
  );
};

export default RemediationCard;
