import { http } from '@/shared/api/client';
import type { KnowledgeGraph } from '@/features/knowledge/concepts/types';

type KnowledgeSnapshotDto = Readonly<{
  projectId: string;
  concepts: readonly {
    id: string;
    name: string;
    description?: string;
    blockRefs?: readonly string[];
    includedInLecture?: boolean;
  }[];
  relations: readonly {
    id: string;
    sourceId: string;
    targetId: string;
    relationType: string;
    confirmed?: boolean;
  }[];
}>;

function mapGraph(dto: KnowledgeSnapshotDto): KnowledgeGraph {
  return {
    nodes: dto.concepts.map((concept) => ({
      id: concept.id,
      label: concept.name,
      group: concept.includedInLecture === false ? 'excluded' : 'included',
      sourceDocumentIds: concept.blockRefs,
    })),
    edges: dto.relations.map((relation) => ({
      id: relation.id,
      source: relation.sourceId,
      target: relation.targetId,
      label: relation.relationType,
    })),
  };
}

export const knowledgeGraphApi = {
  async get(projectId: string, options?: { signal?: AbortSignal }): Promise<KnowledgeGraph> {
    const dto = await http.get<KnowledgeSnapshotDto>(
      `/api/v1/projects/${projectId}/knowledge/graph`,
      { signal: options?.signal },
    );
    return mapGraph(dto);
  },
};