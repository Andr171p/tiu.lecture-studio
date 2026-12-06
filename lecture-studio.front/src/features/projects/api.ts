import { http } from '@/shared/api/client';
import type {
  CreateProjectInput,
  Project,
  ProjectDocument,
  UpdateProjectInput,
} from '@/features/projects/types';

export const projectsApi = {
  list(options?: { signal?: AbortSignal }) {
    return http.get<readonly Project[]>('/api/v1/projects', { signal: options?.signal });
  },
  get(id: string, options?: { signal?: AbortSignal }) {
    return http.get<Project>(`/api/v1/projects/${id}`, { signal: options?.signal });
  },
  create(input: CreateProjectInput) {
    return http.post<Project>('/api/v1/projects', input);
  },
  update(id: string, input: UpdateProjectInput) {
    return http.patch<Project>(`/api/v1/projects/${id}`, input);
  },
  delete(id: string) {
    return http.delete<void>(`/api/v1/projects/${id}`);
  },
  listDocuments(projectId: string, options?: { signal?: AbortSignal }) {
    return http.get<readonly ProjectDocument[]>(`/api/v1/projects/${projectId}/documents`, {
      signal: options?.signal,
    });
  },
  uploadDocument(projectId: string, file: File) {
    const form = new FormData();
    form.append('file', file);
    return http.post<ProjectDocument>(`/api/v1/projects/${projectId}/documents`, form);
  },
  uploadPortrait(projectId: string, file: File) {
    const form = new FormData();
    form.append('file', file);
    return http.post<Project>(`/api/v1/projects/${projectId}/portrait`, form);
  },
};
