export type ProjectStage =
  | 'setup'
  | 'analysis'
  | 'authoring'
  | 'production'
  | 'completed';

export type Project = Readonly<{
  id: string;
  title: string;
  description?: string | null;
  stage?: ProjectStage | null;
  analysisApproved?: boolean;
  authoringApproved?: boolean;
  portraitUploaded?: boolean;
  createdAt?: string;
  updatedAt?: string;
  settings?: ProjectSettings | null;
}>;

export type ProjectSettings = Readonly<{
  targetDurationMinutes?: number | null;
  requiredTopics?: readonly string[] | null;
  tone?: string | null;
  themeId?: string | null;
}>;

export type ProjectDocument = Readonly<{
  id: string;
  filename: string;
  contentType: string;
  createdAt: string;
}>;

export type CreateProjectInput = Readonly<{
  title: string;
  description?: string;
}>;

export type UpdateProjectInput = Readonly<{
  title?: string;
  description?: string;
  settings?: Partial<ProjectSettings>;
}>;
