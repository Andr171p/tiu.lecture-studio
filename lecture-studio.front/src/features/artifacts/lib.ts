import { http } from '@/shared/api/client';

const KIND_EXTENSIONS: Record<string, string> = {
  video: 'mp4',
  speech: 'wav',
  audio: 'wav',
  subtitles: 'srt',
  pptx: 'pptx',
  presentation: 'pptx',
  script: 'md',
  pdf: 'pdf',
};

export function artifactDownloadPath(projectId: string, kind: string): string {
  return `/api/v1/projects/${projectId}/artifacts/${kind}/download`;
}

export function artifactFileName(projectId: string, kind: string): string {
  const ext = KIND_EXTENSIONS[kind] ?? 'bin';
  return `${projectId}-${kind}.${ext}`;
}

/** Authenticated download — plain <a href> cannot send Bearer token and saves error JSON as download.json. */
export async function downloadArtifact(projectId: string, kind: string): Promise<void> {
  const blob = await http.getBlob(artifactDownloadPath(projectId, kind));
  const objectUrl = URL.createObjectURL(blob);
  try {
    const anchor = document.createElement('a');
    anchor.href = objectUrl;
    anchor.download = artifactFileName(projectId, kind);
    anchor.rel = 'noopener';
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}
