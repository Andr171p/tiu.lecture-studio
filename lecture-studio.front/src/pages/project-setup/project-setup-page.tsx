import { DocumentUploadQueue } from '@/features/knowledge/documents/components/document-upload-queue';
import { JobProgress } from '@/features/jobs';
import { workflowsApi } from '@/features/jobs/api';
import { projectSetupSchema, type ProjectSetupForm } from '@/features/projects/schemas';
import { projectsApi } from '@/features/projects/api';
import { useUpdateProject } from '@/features/projects/queries';
import { formatApiError } from '@/shared/api/errors';
import { Button } from '@/shared/ui/button';
import { Card, CardBody, CardHeader, CardTitle } from '@/shared/ui/card';
import { Input } from '@/shared/ui/input';
import { Label } from '@/shared/ui/label';
import { Alert } from '@/shared/ui/alert';
import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation } from '@tanstack/react-query';
import { useRef, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useParams } from 'react-router-dom';

export function ProjectSetupPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = id ?? '';
  const portraitRef = useRef<HTMLInputElement>(null);
  const updateProject = useUpdateProject(projectId);
  const [jobId, setJobId] = useState<string | undefined>();
  const [portraitStatus, setPortraitStatus] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { isDirty },
  } = useForm<ProjectSetupForm>({
    resolver: zodResolver(projectSetupSchema),
    defaultValues: {
      targetDurationMinutes: 45,
      topics: '',
      tone: 'academic',
    },
  });

  const analyze = useMutation({
    mutationFn: () => workflowsApi.analyze(projectId),
    onSuccess: (data) => setJobId(data.jobId),
  });

  const onSaveSettings = handleSubmit(async (values) => {
    const topics = values.topics
      ? values.topics
          .split(',')
          .map((t: string) => t.trim())
          .filter(Boolean)
      : [];
    await updateProject.mutateAsync({
      settings: {
        targetDurationMinutes: values.targetDurationMinutes,
        topics,
        tone: values.tone,
      },
    });
  });

  const onPortrait = async (files: FileList | null) => {
    if (!files?.[0]) {
      return;
    }
    setPortraitStatus('Загрузка портрета…');
    try {
      await projectsApi.uploadPortrait(projectId, files[0]);
      setPortraitStatus('Портрет загружен');
    } catch (err) {
      setPortraitStatus(formatApiError(err));
    }
  };

  if (!projectId) {
    return null;
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Материалы</CardTitle>
        </CardHeader>
        <CardBody className="space-y-4">
          <DocumentUploadQueue projectId={projectId} />
          <hr className="border-[var(--border)]" />
          <Label>Портрет преподавателя</Label>
          <input
            ref={portraitRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => void onPortrait(e.target.files)}
          />
          <Button variant="secondary" onClick={() => portraitRef.current?.click()}>
            Загрузить фото
          </Button>
          {portraitStatus ? <p className="text-sm text-[var(--muted)]">{portraitStatus}</p> : null}
        </CardBody>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Параметры лекции</CardTitle>
        </CardHeader>
        <CardBody className="space-y-4">
          <form
            className="space-y-3"
            onSubmit={(e) => {
              void onSaveSettings(e);
            }}
          >
            <div className="space-y-1">
              <Label htmlFor="duration">Длительность (мин)</Label>
              <Input
                id="duration"
                type="number"
                {...register('targetDurationMinutes', { valueAsNumber: true })}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="topics">Темы (через запятую)</Label>
              <Input id="topics" {...register('topics')} />
            </div>
            <div className="space-y-1">
              <Label htmlFor="tone">Тон</Label>
              <Input id="tone" placeholder="academic" {...register('tone')} />
            </div>
            <Button type="submit" variant="secondary" loading={updateProject.isPending}>
              {isDirty ? 'Сохранить настройки' : 'Настройки сохранены'}
            </Button>
          </form>

          {updateProject.isError ? (
            <Alert variant="error">{formatApiError(updateProject.error)}</Alert>
          ) : null}

          <div className="border-t border-[var(--border)] pt-4">
            <Button onClick={() => analyze.mutate()} loading={analyze.isPending}>
              Запустить анализ
            </Button>
            {analyze.isError ? (
              <Alert className="mt-2" variant="error">
                {formatApiError(analyze.error)}
              </Alert>
            ) : null}
            {jobId ? (
              <hr className="border-[var(--border)]" />
            ) : null}
            <JobProgress jobId={jobId} title="Анализ курса" />
            {jobId ? (
              <Link
                className="mt-3 inline-block text-sm text-[var(--accent)]"
                to={`/projects/${projectId}/analysis`}
              >
                Перейти к результатам анализа →
              </Link>
            ) : null}
          </div>
        </CardBody>
      </Card>
    </div>
  );
}