import { apiBaseUrl } from '@/shared/config/env';

export function artifactDownloadUrl(projectId: string, kind: string): string {
  const base = apiBaseUrl();
  const path = `/api/v1/projects/${projectId}/artifacts/${kind}/download`;
  return base ? `${base}${path}` : path;
}