export type KnowledgeNode = Readonly<{
  id: string;
  label: string;
  group?: string | null;
  coverage?: number | null;
  sourceDocumentIds?: readonly string[];
}>;

export type KnowledgeEdge = Readonly<{
  id: string;
  source: string;
  target: string;
  label?: string | null;
}>;

export type KnowledgeGraph = Readonly<{
  nodes: readonly KnowledgeNode[];
  edges: readonly KnowledgeEdge[];
}>;