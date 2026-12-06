import { useKnowledgeGraph } from '@/features/knowledge/concepts/queries';
import type { KnowledgeEdge, KnowledgeNode } from '@/features/knowledge/concepts/types';
import { Spinner } from '@/shared/ui/spinner';
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  useEdgesState,
  useNodesState,
  type Edge,
  type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import ELK from 'elkjs/lib/elk.bundled.js';
import { useEffect, useState } from 'react';

const elk = new ELK();

async function layoutGraph(nodes: KnowledgeNode[], edges: KnowledgeEdge[]) {
  const graph = {
    id: 'root',
    layoutOptions: {
      'elk.algorithm': 'layered',
      'elk.direction': 'DOWN',
      'elk.spacing.nodeNode': '48',
    },
    children: nodes.map((n) => ({
      id: n.id,
      width: 180,
      height: 48,
    })),
    edges: edges.map((e) => ({
      id: e.id,
      sources: [e.source],
      targets: [e.target],
    })),
  };

  const layout = await elk.layout(graph);
  const positioned = new Map<string, { x: number; y: number }>();
  for (const child of layout.children ?? []) {
    positioned.set(child.id, { x: child.x ?? 0, y: child.y ?? 0 });
  }

  return { positioned };
}

export function KnowledgeGraphPanel({ projectId }: { projectId: string }) {
  const { data, isLoading, isError } = useKnowledgeGraph(projectId);
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [layouting, setLayouting] = useState(false);

  useEffect(() => {
    if (!data?.nodes.length) {
      setNodes([]);
      setEdges([]);
      return;
    }

    let cancelled = false;
    setLayouting(true);

    void layoutGraph([...data.nodes], [...data.edges]).then(({ positioned }) => {
      if (cancelled) {
        return;
      }
      setNodes(
        data.nodes.map((n) => ({
          id: n.id,
          position: positioned.get(n.id) ?? { x: 0, y: 0 },
          data: { label: n.label, coverage: n.coverage },
          type: 'default',
          style: {
            borderRadius: 8,
            border: '1px solid var(--border)',
            padding: 8,
            fontSize: 12,
            background: 'var(--surface)',
          },
        })),
      );
      setEdges(
        data.edges.map((e) => ({
          id: e.id,
          source: e.source,
          target: e.target,
          label: e.label ?? undefined,
        })),
      );
      setLayouting(false);
    });

    return () => {
      cancelled = true;
    };
  }, [data, setEdges, setNodes]);

  if (isLoading || layouting) {
    return (
      <div className="flex h-[420px] items-center justify-center gap-2 text-sm text-[var(--muted)]">
        <Spinner className="size-4" />
        Построение карты знаний…
      </div>
    );
  }

  if (isError) {
    return <p className="text-sm text-[var(--danger)]">Не удалось загрузить граф</p>;
  }

  if (!data?.nodes.length) {
    return (
      <p className="text-sm text-[var(--muted)]">
        Граф появится после завершения анализа. Пока доступна таблица оценок ниже.
      </p>
    );
  }

  return (
    <div className="h-[420px] overflow-hidden rounded-[var(--radius)] border border-[var(--border)]">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        fitView
        proOptions={{ hideAttribution: true }}
      >
        <MiniMap />
        <Controls />
        <Background gap={16} />
      </ReactFlow>
    </div>
  );
}