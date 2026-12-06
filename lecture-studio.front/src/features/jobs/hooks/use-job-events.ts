import { jobsApi } from '@/features/jobs/api';
import { ensureAccessToken } from '@/features/auth/keycloak';
import { jobKeys, mergeJobFromEvent } from '@/features/jobs/queries';
import type { JobSnapshot, JobSsePayload } from '@/features/jobs/types';
import { subscribeSse } from '@/shared/api/sse';
import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';

function parsePayload(data: string): JobSsePayload | null {
  try {
    return JSON.parse(data) as JobSsePayload;
  } catch {
    return null;
  }
}

export function useJobEvents(jobId: string | undefined) {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!jobId) {
      return;
    }

    const abort = new AbortController();
    let subscription: { close: () => void } | undefined;

    void subscribeSse(
      jobsApi.eventsPath(jobId),
      () => ensureAccessToken(30),
      (event) => {
        const payload = parsePayload(event.data);
        if (!payload) {
          return;
        }
        queryClient.setQueryData<JobSnapshot | undefined>(jobKeys.detail(jobId), (prev) =>
          mergeJobFromEvent(prev, event.event, payload),
        );
      },
      abort.signal,
    ).then((sub) => {
      subscription = sub;
    });

    return () => {
      abort.abort();
      subscription?.close();
    };
  }, [jobId, queryClient]);
}