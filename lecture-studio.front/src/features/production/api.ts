import { http } from '@/shared/api/client';
import type { ArtifactItem, ProductionArtifacts, ProductionSettings } from '@/features/production/types';
import { artifactDownloadPath } from '@/features/artifacts/lib';

type ArtifactItemDto = Readonly<{
  kind: string;
  downloadPath: string;
  revision?: number;
  createdAt?: string | null;
}>;

function artifactVersion(item: ArtifactItemDto | undefined): string | null {
  if (!item) {
    return null;
  }
  return `${item.revision ?? 0}:${item.createdAt ?? item.downloadPath}`;
}

function mapArtifacts(items: readonly ArtifactItemDto[]): ProductionArtifacts {
  const mapped: ArtifactItem[] = items.map((item) => ({
    kind: item.kind,
    downloadPath: item.downloadPath,
    revision: item.revision,
    createdAt: item.createdAt,
  }));
  const byKind = new Map(mapped.map((item) => [item.kind, item]));
  const video = byKind.get('video');
  const audio = byKind.get('speech') ?? byKind.get('audio');
  return {
    items: mapped,
    hasVideo: Boolean(video),
    hasAudio: Boolean(audio),
    videoVersion: artifactVersion(video),
    audioVersion: artifactVersion(audio),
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
    const bust = `t=${Date.now()}`;
    return http.getBlob(`${artifactDownloadPath(projectId, kind)}?${bust}`, {
      signal: options?.signal,
    });
  },
};
