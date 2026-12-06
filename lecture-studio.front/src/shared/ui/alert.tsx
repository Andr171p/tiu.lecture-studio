import { cn } from '@/shared/lib/cn';
import type { HTMLAttributes } from 'react';

type Variant = 'info' | 'error' | 'success' | 'warning';

const variants: Record<Variant, string> = {
  info: 'border-[var(--border)] bg-[var(--surface)] text-[var(--foreground)]',
  error: 'border-red-200 bg-[var(--danger-muted)] text-[var(--danger)]',
  success: 'border-green-200 bg-[var(--success-muted)] text-[var(--success)]',
  warning: 'border-amber-200 bg-amber-50 text-[var(--warning)]',
};

export function Alert({
  className,
  variant = 'info',
  ...props
}: HTMLAttributes<HTMLDivElement> & { variant?: Variant }) {
  return (
    <div
      role="alert"
      className={cn('rounded-[var(--radius)] border px-3 py-2 text-sm', variants[variant], className)}
      {...props}
    />
  );
}