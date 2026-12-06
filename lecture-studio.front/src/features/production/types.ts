export type ProductionSettings = Readonly<{
  voiceId?: string | null;
  avatarEnabled?: boolean;
  portraitDocumentId?: string | null;
  consentGiven?: boolean;
}>;

export type ArtifactKind = 'video' | 'speech' | 'subtitles' | 'pptx' | 'script' | 'pdf' | 'audio';

export type ArtifactItem = Readonly<{
  kind: string;
  downloadPath: string;
}>;

export type ProductionArtifacts = Readonly<{
  items: readonly ArtifactItem[];
  hasVideo: boolean;
  hasAudio: boolean;
}>;
