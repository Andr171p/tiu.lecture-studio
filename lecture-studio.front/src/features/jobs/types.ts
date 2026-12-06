export type JobStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';

export type JobSnapshot = Readonly<{
  id: string;
  type: string;
  status: JobStatus;
  progressPercent?: number | null;
  stage?: string | null;
  message?: string | null;
  processedCount?: number | null;
  totalCount?: number | null;
  error?: string | null;
  projectId?: string | null;
}>;

export type JobAccepted = Readonly<{
  jobId: string;
}>;

export type JobSsePayload = Readonly<{
  jobId?: string;
  status?: JobStatus;
  progress?: number;
  progressPercent?: number;
  stage?: string;
  message?: string;
  artifactId?: string;
  error?: string;
  job?: JobSnapshot;
}>;