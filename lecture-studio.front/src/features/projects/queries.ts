import { projectsApi } from '@/features/projects/api';
import type { CreateProjectInput, UpdateProjectInput } from '@/features/projects/types';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

export const projectKeys = {
  all: ['projects'] as const,
  detail: (id: string) => ['projects', id] as const,
  documents: (id: string) => ['projects', id, 'documents'] as const,
};

export function useProjects() {
  return useQuery({
    queryKey: projectKeys.all,
    queryFn: ({ signal }) => projectsApi.list({ signal }),
  });
}

export function useProject(id: string | undefined) {
  return useQuery({
    queryKey: id ? projectKeys.detail(id) : ['projects', 'none'],
    queryFn: ({ signal }) => {
      if (!id) {
        throw new Error('project id required');
      }
      return projectsApi.get(id, { signal });
    },
    enabled: Boolean(id),
  });
}

export function useProjectDocuments(projectId: string | undefined) {
  return useQuery({
    queryKey: projectId ? projectKeys.documents(projectId) : ['projects', 'none', 'documents'],
    queryFn: ({ signal }) => {
      if (!projectId) {
        throw new Error('project id required');
      }
      return projectsApi.listDocuments(projectId, { signal });
    },
    enabled: Boolean(projectId),
  });
}

export function useCreateProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: CreateProjectInput) => projectsApi.create(input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: projectKeys.all });
    },
  });
}

export function useUpdateProject(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: UpdateProjectInput) => projectsApi.update(id, input),
    onSuccess: (data) => {
      queryClient.setQueryData(projectKeys.detail(id), data);
      void queryClient.invalidateQueries({ queryKey: projectKeys.all });
    },
  });
}

export function useUploadProjectDocument(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => projectsApi.uploadDocument(projectId, file),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: projectKeys.documents(projectId) });
    },
  });
}
