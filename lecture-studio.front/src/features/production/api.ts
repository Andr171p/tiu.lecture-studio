import { http } from '@/shared/api/client';
import type { ArtifactItem, ProductionArtifacts, ProductionSettings } from '@/features/production/types';
import { artifactDownloadPath } from '@/features/artifacts/lib';

type ArtifactItemDto = Readonly<{
  kind: string;
  downloadPath: string;
}>;

function mapArtifacts(items: readonly ArtifactItemDto[]): ProductionArtifacts {
  const mapped: ArtifactItem[] = items.map((item) => ({
    kind: item.kind,
    downloadPath: item.downloadPath,
  }));
  const kinds = new Set(mapped.map((item) => item.kind));
  return {
    items: mapped,
    hasVideo: kinds.has('video'),
    hasAudio: kinds.has('speech') || kinds.has('audio'),
  };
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
  getArtifactBlob(projectId: string, kind: string, options?: { signal?: AbortSignal }) {
    return http.getBlob(artifactDownloadPath(projectId, kind), { signal: options?.signal });
  },
};
