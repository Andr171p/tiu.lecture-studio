export type ProductionSettings = Readonly<{
  voiceId?: string | null;
  avatarEnabled?: boolean;
  portraitDocumentId?: string | null;
  consentGiven?: boolean;
}>;

export type ProductionArtifacts = Readonly<{
  videoUrl?: string | null;
  audioUrl?: string | null;
  subtitlesUrl?: string | null;
  pptxUrl?: string | null;
  pdfUrl?: string | null;
  scriptUrl?: string | null;
}>;