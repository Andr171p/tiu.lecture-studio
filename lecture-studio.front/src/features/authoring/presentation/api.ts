import { http } from '@/shared/api/client';
import type { PresentationSpec, PresentationTheme, SlideSpec } from '@/features/authoring/presentation/types';

const STATIC_THEMES: readonly PresentationTheme[] = [
  { id: 'academic', name: 'Academic' },
  { id: 'minimal', name: 'Minimal' },
  { id: 'technical', name: 'Technical' },
  { id: 'editorial', name: 'Editorial' },
];

export const presentationApi = {
  get(projectId: string, options?: { signal?: AbortSignal }) {
    return http.get<PresentationSpec>(`/api/v1/projects/${projectId}/authoring/presentation`, {
      signal: options?.signal,
    });
  },
  patchSlide(projectId: string, slideId: string, body: { version: number; slide: SlideSpec }) {
    return http.patch<PresentationSpec>(
      `/api/v1/projects/${projectId}/authoring/presentation/slides/${slideId}`,
      body,
    );
  },
  async themes(projectId: string): Promise<readonly PresentationTheme[]> {
    try {
      return await http.get<readonly PresentationTheme[]>(
        `/api/v1/projects/${projectId}/authoring/presentation/themes`,
      );
    } catch {
      return STATIC_THEMES;
    }
  },
  pptxExportPath(projectId: string): string {
    return `/api/v1/projects/${projectId}/authoring/presentation/export/pptx`;
  },
};