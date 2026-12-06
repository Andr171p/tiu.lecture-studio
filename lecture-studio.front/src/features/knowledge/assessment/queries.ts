import { analysisApi } from '@/features/knowledge/assessment/api';
import type { ProjectAnalysis } from '@/features/knowledge/assessment/types';
import { projectKeys } from '@/features/projects/queries';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

export const analysisKeys = {
  detail: (projectId: string) => ['analysis', projectId] as const,
};

export function useProjectAnalysis(projectId: string | undefined) {
  return useQuery({
    queryKey: projectId ? analysisKeys.detail(projectId) : ['analysis', 'none'],
    queryFn: ({ signal }) => {
      if (!projectId) {
        throw new Error('projectId required');
      }
      return analysisApi.get(projectId, { signal });
    },
    enabled: Boolean(projectId),
  });
}

export function usePatchAnalysisBlock(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (args: {
      blockId: string;
      selected?: boolean;
      reason?: string | null;
    }) =>
      analysisApi.patchBlockSelection(projectId, args.blockId, {
        selected: args.selected ?? false,
        reason: args.reason,
      }),
    onSuccess: (block) => {
      queryClient.setQueryData<ProjectAnalysis | undefined>(analysisKeys.detail(projectId), (prev) => {
        if (!prev) {
          return prev;
        }
        return {
          ...prev,
          blocks: prev.blocks.map((item) => (item.id === block.id ? block : item)),
        };
      });
    },
  });
}

export function useApproveAnalysis(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => analysisApi.approve(projectId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: analysisKeys.detail(projectId) });
      void queryClient.invalidateQueries({ queryKey: projectKeys.detail(projectId) });
    },
  });
}