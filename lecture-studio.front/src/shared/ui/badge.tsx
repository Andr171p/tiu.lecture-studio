import { cn } from '@/shared/lib/cn';
import type { HTMLAttributes } from 'react';

type Tone = 'default' | 'accent' | 'success' | 'warning' | 'danger';

const tones: Record<Tone, string> = {
  default: 'bg-slate-100 text-slate-700',
  accent: 'bg-[var(--accent-muted)] text-[var(--accent)]',
  success: 'bg-[var(--success-muted)] text-[var(--success)]',
  warning: 'bg-amber-100 text-amber-800',
  danger: 'bg-[var(--danger-muted)] text-[var(--danger)]',
};

export function Badge({
  className,
  tone = 'default',
  ...props
}: HTMLAttributes<HTMLSpanElement> & { tone?: Tone }) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium',
        tones[tone],
        className,
      )}
      {...props}
    />
  );
}