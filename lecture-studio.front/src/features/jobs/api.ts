import { http } from '@/shared/api/client';
import type { JobAccepted, JobSnapshot } from '@/features/jobs/types';

type JobDto = Readonly<{
  id: string;
  projectId: string;
  workflowType: string;
  status: JobSnapshot['status'];
  progress: number;
  message: string;
  error?: string | null;
}>;

type WorkflowStartedDto = Readonly<{
  jobId: string;
}>;

function mapJob(dto: JobDto): JobSnapshot {
  return {
    id: dto.id,
    projectId: dto.projectId,
    type: dto.workflowType,
    status: dto.status,
    progressPercent: dto.progress,
    message: dto.message,
    error: dto.error ?? null,
  };
}

export const jobsApi = {
  async get(id: string, options?: { signal?: AbortSignal }): Promise<JobSnapshot> {
    const dto = await http.get<JobDto>(`/api/v1/jobs/${id}`, { signal: options?.signal });
    return mapJob(dto);
  },
  async listForProject(projectId: string, options?: { signal?: AbortSignal }): Promise<JobSnapshot[]> {
    const rows = await http.get<readonly JobDto[]>(`/api/v1/projects/${projectId}/jobs`, {
      signal: options?.signal,
    });
    return rows.map(mapJob);
  },
  eventsPath(id: string) {
    return `/api/v1/jobs/${id}/events`;
  },
};

async function startWorkflow(path: string): Promise<JobAccepted> {
  const dto = await http.post<WorkflowStartedDto>(path);
  return { jobId: dto.jobId };
}

export const workflowsApi = {
  analyze(projectId: string): Promise<JobAccepted> {
    return startWorkflow(`/api/v1/projects/${projectId}/workflows/analyze`);
  },
  author(projectId: string): Promise<JobAccepted> {
    return startWorkflow(`/api/v1/projects/${projectId}/workflows/author`);
  },
  produce(projectId: string): Promise<JobAccepted> {
    return startWorkflow(`/api/v1/projects/${projectId}/workflows/produce`);
  },
};