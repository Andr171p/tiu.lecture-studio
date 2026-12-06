import { productionApi } from '@/features/production/api';
import type { ProductionSettings } from '@/features/production/types';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

export const productionKeys = {
  settings: (projectId: string) => ['production', projectId, 'settings'] as const,
  artifacts: (projectId: string) => ['production', projectId, 'artifacts'] as const,
  voices: (projectId: string) => ['production', projectId, 'voices'] as const,
};

export function useProductionSettings(projectId: string | undefined) {
  return useQuery({
    queryKey: projectId ? productionKeys.settings(projectId) : ['production', 'none'],
    queryFn: ({ signal }) => {
      if (!projectId) {
        throw new Error('projectId required');
      }
      return productionApi.getSettings(projectId, { signal });
    },
    enabled: Boolean(projectId),
  });
}

export function useProductionArtifacts(projectId: string | undefined, enabled = true) {
  return useQuery({
    queryKey: projectId ? productionKeys.artifacts(projectId) : ['production', 'artifacts', 'none'],
    queryFn: ({ signal }) => {
      if (!projectId) {
        throw new Error('projectId required');
      }
      return productionApi.getArtifacts(projectId, { signal });
    },
    enabled: Boolean(projectId) && enabled,
  });
}

export function useProductionVoices(projectId: string) {
  return useQuery({
    queryKey: productionKeys.voices(projectId),
    queryFn: () => productionApi.listVoices(projectId),
  });
}

export function useUpdateProductionSettings(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: ProductionSettings) => productionApi.patchSettings(projectId, body),
    onSuccess: (data) => {
      queryClient.setQueryData(productionKeys.settings(projectId), data);
    },
  });
}