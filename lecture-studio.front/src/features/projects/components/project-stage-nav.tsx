import { cn } from '@/shared/lib/cn';
import { NavLink, useParams } from 'react-router-dom';

const stages = [
  { key: 'setup', label: 'Настройка', path: 'setup' },
  { key: 'analysis', label: 'Анализ', path: 'analysis' },
  { key: 'editor', label: 'Редактор', path: 'editor' },
  { key: 'production', label: 'Продакшн', path: 'production' },
] as const;

export function ProjectStageNav({ className }: { className?: string }) {
  const { id } = useParams<{ id: string }>();

  if (!id) {
    return null;
  }

  return (
    <nav className={cn('flex flex-wrap gap-1', className)} aria-label="Этапы проекта">
      {stages.map((stage) => (
        <NavLink
          key={stage.key}
          to={`/projects/${id}/${stage.path}`}
          className={({ isActive }) =>
            cn(
              'rounded-[var(--radius)] px-3 py-1.5 text-sm font-medium transition-colors',
              isActive
                ? 'bg-[var(--accent-muted)] text-[var(--accent)]'
                : 'text-[var(--muted)] hover:bg-[var(--surface)] hover:text-[var(--foreground)]',
            )
          }
        >
          {stage.label}
        </NavLink>
      ))}
    </nav>
  );
}