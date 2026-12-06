import { knowledgeGraphApi } from '@/features/knowledge/concepts/api';
import { useQuery } from '@tanstack/react-query';

export const knowledgeGraphKeys = {
  detail: (projectId: string) => ['knowledge-graph', projectId] as const,
};

export function useKnowledgeGraph(projectId: string | undefined) {
  return useQuery({
    queryKey: projectId ? knowledgeGraphKeys.detail(projectId) : ['knowledge-graph', 'none'],
    queryFn: ({ signal }) => {
      if (!projectId) {
        throw new Error('projectId required');
      }
      return knowledgeGraphApi.get(projectId, { signal });
    },
    enabled: Boolean(projectId),
  });
}