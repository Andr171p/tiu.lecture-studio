import { jobsApi } from '@/features/jobs/api';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import type { JobSnapshot, JobSsePayload } from '@/features/jobs/types';

export const jobKeys = {
  detail: (id: string) => ['jobs', id] as const,
};

export function useJob(id: string | undefined, enabled = true) {
  return useQuery({
    queryKey: id ? jobKeys.detail(id) : ['jobs', 'none'],
    queryFn: ({ signal }) => {
      if (!id) {
        throw new Error('job id required');
      }
      return jobsApi.get(id, { signal });
    },
    enabled: Boolean(id) && enabled,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === 'completed' || status === 'failed' || status === 'cancelled') {
        return false;
      }
      return 5000;
    },
  });
}

export function mergeJobFromEvent(prev: JobSnapshot | undefined, event: string, data: JobSsePayload): JobSnapshot | undefined {
  const fromEvent: JobSnapshot | undefined =
    data.job ??
    (data.jobId || data.status
      ? {
          id: data.jobId ?? prev?.id ?? '',
          type: prev?.type ?? '',
          status: data.status ?? prev?.status ?? 'running',
          progressPercent: data.progressPercent ?? data.progress ?? prev?.progressPercent,
          message: data.message ?? prev?.message,
          error: data.error ?? prev?.error,
          projectId: prev?.projectId,
        }
      : undefined);
  const base = fromEvent ?? prev;
  if (!base) {
    return undefined;
  }

  if (event === 'job.failed' || data.error) {
    return {
      ...base,
      status: 'failed',
      error: data.error ?? base.error ?? 'Ошибка выполнения',
      message: data.message ?? base.message,
    };
  }

  if (event === 'job.completed') {
    return {
      ...base,
      status: 'completed',
      progressPercent: 100,
      message: data.message ?? base.message,
    };
  }

  const progress = data.progressPercent ?? data.progress ?? base.progressPercent;
  return {
    ...base,
    status: data.status ?? (base.status === 'pending' ? 'running' : base.status),
    progressPercent: progress,
    stage: data.stage ?? base.stage,
    message: data.message ?? base.message,
  };
}

export function useJobCacheUpdater() {
  const queryClient = useQueryClient();
  return (jobId: string, updater: (prev: JobSnapshot | undefined) => JobSnapshot | undefined) => {
    queryClient.setQueryData(jobKeys.detail(jobId), updater);
  };
}