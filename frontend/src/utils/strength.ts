import zxcvbn from 'zxcvbn';

export const STRENGTH_LABELS = ['Very weak', 'Weak', 'Fair', 'Strong', 'Very strong'] as const;

// Tailwind classes per score 0-4.
export const STRENGTH_BAR = [
  'bg-rose-500',
  'bg-orange-500',
  'bg-amber-400',
  'bg-emerald-400',
  'bg-emerald-500',
] as const;

export const STRENGTH_TEXT = [
  'text-rose-400',
  'text-orange-400',
  'text-amber-300',
  'text-emerald-400',
  'text-emerald-300',
] as const;

export interface PasswordScore {
  score: number;
  feedback: string;
}

export function scorePassword(password: string): PasswordScore {
  if (!password) return { score: 0, feedback: '' };
  const result = zxcvbn(password.slice(0, 256));
  const feedback = result.feedback.warning || result.feedback.suggestions[0] || '';
  return { score: result.score, feedback };
}
