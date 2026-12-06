export type SlideSpec = Readonly<{
  id: string;
  title: string;
  layout?: string;
  bullets?: readonly string[];
  speakerNotes?: string;
  spokenText?: string;
  blockRefs?: readonly string[];
  diagram?: Record<string, unknown> | null;
  version?: number;
}>;

export type PresentationSpec = Readonly<{
  projectId: string;
  themeId?: string;
  slides: readonly SlideSpec[];
}>;

export type PresentationTheme = Readonly<{
  id: string;
  name: string;
}>;