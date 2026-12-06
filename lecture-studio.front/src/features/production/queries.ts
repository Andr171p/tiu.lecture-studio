import { productionApi } from '@/features/production/api';
import type { ProductionSettings } from '@/features/production/types';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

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

/** Loads artifact bytes with Bearer auth and exposes a blob: URL for <video>/<audio>. */
export function useArtifactObjectUrl(
  projectId: string | undefined,
  kind: string | undefined,
  enabled: boolean,
  version: string | null | undefined,
) {
  const [url, setUrl] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isError, setIsError] = useState(false);

  useEffect(() => {
    if (!projectId || !kind || !enabled) {
      setUrl(null);
      setIsLoading(false);
      setIsError(false);
      return;
    }

    let cancelled = false;
    let objectUrl: string | null = null;
    setIsLoading(true);
    setIsError(false);
    setUrl(null);

    void productionApi
      .getArtifactBlob(projectId, kind)
      .then((blob) => {
        if (cancelled) {
          return;
        }
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
        setIsLoading(false);
      })
      .catch(() => {
        if (cancelled) {
          return;
        }
        setIsError(true);
        setIsLoading(false);
      });

    return () => {
      cancelled = true;
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [projectId, kind, enabled, version]);

  return { url, isLoading, isError };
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
