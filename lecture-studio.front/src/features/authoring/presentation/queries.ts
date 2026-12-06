import { presentationApi } from '@/features/authoring/presentation/api';
import type { SlideSpec } from '@/features/authoring/presentation/types';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

export const presentationKeys = {
  detail: (projectId: string) => ['presentation', projectId] as const,
  themes: (projectId: string) => ['presentation', projectId, 'themes'] as const,
};

export function usePresentation(projectId: string | undefined) {
  return useQuery({
    queryKey: projectId ? presentationKeys.detail(projectId) : ['presentation', 'none'],
    queryFn: ({ signal }) => {
      if (!projectId) {
        throw new Error('projectId required');
      }
      return presentationApi.get(projectId, { signal });
    },
    enabled: Boolean(projectId),
  });
}

export function usePresentationThemes(projectId: string) {
  return useQuery({
    queryKey: presentationKeys.themes(projectId),
    queryFn: () => presentationApi.themes(projectId),
  });
}

export function useSaveSlide(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (args: { slideId: string; version: number; slide: SlideSpec }) =>
      presentationApi.patchSlide(projectId, args.slideId, {
        version: args.version,
        slide: args.slide,
      }),
    onSuccess: (data) => {
      queryClient.setQueryData(presentationKeys.detail(projectId), data);
    },
  });
}