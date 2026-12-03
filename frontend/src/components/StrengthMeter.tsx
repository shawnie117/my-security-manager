import { scorePassword, STRENGTH_BAR, STRENGTH_LABELS, STRENGTH_TEXT } from '../utils/strength';

interface Props {
  password: string;
}

export function StrengthMeter({ password }: Props) {
  if (!password) return null;
  const { score, feedback } = scorePassword(password);

  return (
    <div className="mt-2" aria-live="polite">
      <div className="flex gap-1" role="meter" aria-valuemin={0} aria-valuemax={4} aria-valuenow={score} aria-label="Password strength">
        {[0, 1, 2, 3, 4].map((segment) => (
          <div
            key={segment}
            className={`h-1.5 flex-1 rounded-full transition-colors ${segment <= score ? STRENGTH_BAR[score] : 'bg-slate-800'}`}
          />
        ))}
      </div>
      <div className="mt-1 flex items-center justify-between text-xs">
        <span className={STRENGTH_TEXT[score]}>{STRENGTH_LABELS[score]}</span>
        {feedback && <span className="truncate pl-2 text-slate-500">{feedback}</span>}
      </div>
    </div>
  );
}

export function StrengthBadge({ score }: { score: number }) {
  const clamped = Math.max(0, Math.min(4, score));
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border border-slate-700 bg-slate-800/80 px-2.5 py-0.5 text-xs font-medium ${STRENGTH_TEXT[clamped]}`}
    >
      <span className={`h-2 w-2 rounded-full ${STRENGTH_BAR[clamped]}`} aria-hidden="true" />
      {STRENGTH_LABELS[clamped]}
    </span>
  );
}
