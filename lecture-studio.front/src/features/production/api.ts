import { apiBaseUrl } from '@/shared/config/env';
import { http } from '@/shared/api/client';
import type { ProductionArtifacts, ProductionSettings } from '@/features/production/types';

type ArtifactItemDto = Readonly<{
  kind: string;
  downloadPath: string;
}>;

function artifactUrl(downloadPath: string): string {
  const base = apiBaseUrl();
  return base ? `${base}${downloadPath}` : downloadPath;
}

const KIND_TO_FIELD: Record<string, keyof ProductionArtifacts> = {
  video: 'videoUrl',
  speech: 'audioUrl',
  audio: 'audioUrl',
  subtitles: 'subtitlesUrl',
  pptx: 'pptxUrl',
  presentation: 'pptxUrl',
  pdf: 'pdfUrl',
  script: 'scriptUrl',
};

function mapArtifacts(items: readonly ArtifactItemDto[]): ProductionArtifacts {
  const result: Record<string, string> = {};
  for (const item of items) {
    const field = KIND_TO_FIELD[item.kind];
    if (field && !result[field]) {
      result[field] = artifactUrl(item.downloadPath);
    }
  }
  return result as ProductionArtifacts;
}

export const productionApi = {
  getSettings(projectId: string, options?: { signal?: AbortSignal }) {
    return http.get<ProductionSettings>(`/api/v1/projects/${projectId}/production/settings`, {
      signal: options?.signal,
    });
  },
  patchSettings(projectId: string, body: ProductionSettings) {
    return http.patch<ProductionSettings>(`/api/v1/projects/${projectId}/production/settings`, body);
  },
  listVoices(projectId: string) {
    return http.get<readonly { id: string; name: string }[]>(
      `/api/v1/projects/${projectId}/production/voices`,
    );
  },
  async getArtifacts(projectId: string, options?: { signal?: AbortSignal }): Promise<ProductionArtifacts> {
    const items = await http.get<readonly ArtifactItemDto[]>(
      `/api/v1/projects/${projectId}/artifacts`,
      { signal: options?.signal },
    );
    return mapArtifacts(items);
  },
};