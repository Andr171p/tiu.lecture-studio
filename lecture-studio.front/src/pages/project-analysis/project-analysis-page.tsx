import { AssessmentTable } from '@/features/knowledge/assessment/components/assessment-table';
import {
  useApproveAnalysis,
  useProjectAnalysis,
} from '@/features/knowledge/assessment/queries';
import { KnowledgeGraphPanel } from '@/features/knowledge/concepts/components/knowledge-graph';
import { JobProgress } from '@/features/jobs';
import { workflowsApi } from '@/features/jobs/api';
import { formatApiError } from '@/shared/api/errors';
import { Button } from '@/shared/ui/button';
import { Card, CardBody, CardHeader, CardTitle } from '@/shared/ui/card';
import { Alert } from '@/shared/ui/alert';
import { Spinner } from '@/shared/ui/spinner';
import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';

export function ProjectAnalysisPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = id ?? '';
  const { data, isLoading, isError } = useProjectAnalysis(projectId);
  const approve = useApproveAnalysis(projectId);
  const [authorJobId, setAuthorJobId] = useState<string | undefined>();

  const author = useMutation({
    mutationFn: () => workflowsApi.author(projectId),
    onSuccess: (res) => setAuthorJobId(res.jobId),
  });

  if (!projectId) {
    return null;
  }

  return (
    <div className="space-y-6">
      {isLoading ? (
        <div className="flex items-center gap-2 text-[var(--muted)]">
          <Spinner className="size-4" />
          Загрузка анализа…
        </div>
      ) : null}
      {isError ? <Alert variant="error">Не удалось загрузить анализ</Alert> : null}

      {data ? (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-[var(--muted)]">
              Отбор утверждён: {data.approved ? 'да' : 'нет'} · блоков: {data.blocks.length}
            </p>
            <div className="flex flex-wrap gap-2">
              <Button
                variant="secondary"
                loading={approve.isPending}
                onClick={() => approve.mutate()}
              >
                Утвердить отбор
              </Button>
              <Button loading={author.isPending} onClick={() => author.mutate()}>
                Сгенерировать лекцию
              </Button>
            </div>
          </div>

          {approve.isError ? (
            <Alert variant="error">{formatApiError(approve.error)}</Alert>
          ) : null}
          {author.isError ? <Alert variant="error">{formatApiError(author.error)}</Alert> : null}

          <Card>
            <CardHeader>
              <CardTitle>Карта знаний</CardTitle>
            </CardHeader>
            <CardBody>
              <KnowledgeGraphPanel projectId={projectId} />
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Оценки блоков</CardTitle>
            </CardHeader>
            <CardBody>
              <AssessmentTable projectId={projectId} blocks={data.blocks} />
            </CardBody>
          </Card>

          <JobProgress jobId={authorJobId} title="Генерация лекции" />
          {authorJobId ? (
            <Link className="text-sm text-[var(--accent)]" to={`/projects/${projectId}/editor`}>
              Открыть редактор →
            </Link>
          ) : null}
        </>
      ) : null}
    </div>
  );
}