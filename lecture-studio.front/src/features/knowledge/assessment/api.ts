import { projectsApi } from '@/features/projects/api';
import { http } from '@/shared/api/client';
import type { AssessmentBlock, ProjectAnalysis } from '@/features/knowledge/assessment/types';

type BlockScoreDto = Readonly<{
  blockId: string;
  text: string;
  structural: number;
  semantic: number;
  educational: number;
  uniqueness: number;
  total: number;
  rationale: string;
  manualTotal?: number | null;
  overrideReason?: string | null;
  selected: boolean;
}>;

function blockTitle(text: string): string {
  const line = text.split('\n', 1)[0]?.trim() ?? '';
  return line.length > 80 ? `${line.slice(0, 77)}…` : line || 'Блок';
}

function mapBlock(dto: BlockScoreDto): AssessmentBlock {
  return {
    id: dto.blockId,
    title: blockTitle(dto.text),
    structural: dto.structural,
    semantic: dto.semantic,
    educational: dto.educational,
    uniqueness: dto.uniqueness,
    total: dto.total,
    rationale: dto.rationale,
    selected: dto.selected,
    manualTotal: dto.manualTotal,
    overrideReason: dto.overrideReason,
  };
}

export const analysisApi = {
  async get(projectId: string, options?: { signal?: AbortSignal }): Promise<ProjectAnalysis> {
    const [blocks, project] = await Promise.all([
      http.get<readonly BlockScoreDto[]>(`/api/v1/projects/${projectId}/knowledge/blocks`, {
        signal: options?.signal,
      }),
      projectsApi.get(projectId, { signal: options?.signal }),
    ]);
    return {
      projectId,
      blocks: blocks.map(mapBlock),
      approved: project.analysisApproved,
    };
  },
  async patchBlockSelection(
    projectId: string,
    blockId: string,
    body: { selected: boolean; reason?: string | null },
  ): Promise<AssessmentBlock> {
    const dto = await http.patch<BlockScoreDto>(
      `/api/v1/projects/${projectId}/knowledge/blocks/${blockId}/selection`,
      { selected: body.selected, reason: body.reason ?? undefined },
    );
    return mapBlock(dto);
  },
  async patchBlockScore(
    projectId: string,
    blockId: string,
    body: { manualTotal: number; overrideReason?: string | null },
  ): Promise<AssessmentBlock> {
    const dto = await http.patch<BlockScoreDto>(
      `/api/v1/projects/${projectId}/knowledge/blocks/${blockId}/score`,
      { manualTotal: body.manualTotal, overrideReason: body.overrideReason ?? undefined },
    );
    return mapBlock(dto);
  },
  approve(projectId: string) {
    return http.post<{ analysisApproved: boolean }>(
      `/api/v1/projects/${projectId}/approvals/analysis`,
      { approved: true },
    );
  },
};