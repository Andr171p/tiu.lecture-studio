export type AssessmentBlock = Readonly<{
  id: string;
  title: string;
  structural: number;
  semantic: number;
  educational: number;
  uniqueness: number;
  total: number;
  rationale: string;
  selected: boolean;
  manualTotal?: number | null;
  overrideReason?: string | null;
  selectionReason?: string | null;
}>;

export type ProjectAnalysis = Readonly<{
  projectId: string;
  blocks: readonly AssessmentBlock[];
  approved?: boolean;
}>;