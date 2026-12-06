import { useJob } from '@/features/jobs/queries';
import { useJobEvents } from '@/features/jobs/hooks/use-job-events';
import { Badge } from '@/shared/ui/badge';
import { Card, CardBody, CardHeader, CardTitle } from '@/shared/ui/card';
import { ProgressBar } from '@/shared/ui/progress';
import { Spinner } from '@/shared/ui/spinner';
import type { JobStatus } from '@/features/jobs/types';

const statusLabels: Record<JobStatus, string> = {
  pending: 'В очереди',
  running: 'Выполняется',
  completed: 'Завершено',
  failed: 'Ошибка',
  cancelled: 'Отменено',
};

const statusTone: Record<JobStatus, 'default' | 'accent' | 'success' | 'danger' | 'warning'> = {
  pending: 'default',
  running: 'accent',
  completed: 'success',
  failed: 'danger',
  cancelled: 'warning',
};

export function JobProgress({ jobId, title = 'Ход выполнения' }: { jobId?: string; title?: string }) {
  const { data: job, isLoading, isError } = useJob(jobId);
  useJobEvents(jobId);

  if (!jobId) {
    return null;
  }

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle>{title}</CardTitle>
        {job ? <Badge tone={statusTone[job.status]}>{statusLabels[job.status]}</Badge> : null}
      </CardHeader>
      <CardBody className="space-y-3">
        {isLoading ? (
          <div className="flex items-center gap-2 text-sm text-[var(--muted)]">
            <Spinner className="size-4" />
            Загрузка статуса…
          </div>
        ) : null}
        {isError ? (
          <p className="text-sm text-[var(--danger)]">Не удалось загрузить статус задачи</p>
        ) : null}
        {job ? (
          <>
            {job.stage ? <p className="text-sm font-medium">{job.stage}</p> : null}
            {job.message ? <p className="text-sm text-[var(--muted)]">{job.message}</p> : null}
            <ProgressBar
              value={job.progressPercent ?? undefined}
              indeterminate={job.progressPercent == null && job.status === 'running'}
            />
            {job.processedCount != null && job.totalCount != null ? (
              <p className="text-xs text-[var(--muted)]">
                Обработано: {job.processedCount} / {job.totalCount}
              </p>
            ) : null}
            {job.error ? <p className="text-sm text-[var(--danger)]">{job.error}</p> : null}
          </>
        ) : null}
      </CardBody>
    </Card>
  );
}