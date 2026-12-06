import { artifactDownloadUrl } from '@/features/artifacts/lib';
import { JobProgress } from '@/features/jobs';
import { workflowsApi } from '@/features/jobs/api';
import {
  useProductionArtifacts,
  useProductionSettings,
  useProductionVoices,
  useUpdateProductionSettings,
} from '@/features/production/queries';
import { formatApiError } from '@/shared/api/errors';
import { Button } from '@/shared/ui/button';
import { Card, CardBody, CardHeader, CardTitle } from '@/shared/ui/card';
import { Label } from '@/shared/ui/label';
import { Alert } from '@/shared/ui/alert';
import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { useParams } from 'react-router-dom';

export function ProjectProductionPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = id ?? '';
  const { data: settings, isLoading } = useProductionSettings(projectId);
  const { data: voices } = useProductionVoices(projectId);
  const updateSettings = useUpdateProductionSettings(projectId);
  const [jobId, setJobId] = useState<string | undefined>();
  const { data: artifacts, refetch: refetchArtifacts } = useProductionArtifacts(
    projectId,
    Boolean(jobId),
  );

  const produce = useMutation({
    mutationFn: () => workflowsApi.produce(projectId),
    onSuccess: async (res) => {
      setJobId(res.jobId);
      await refetchArtifacts();
    },
  });

  if (!projectId) {
    return null;
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Озвучка и аватар</CardTitle>
        </CardHeader>
        <CardBody className="space-y-4">
          {isLoading ? <p className="text-sm text-[var(--muted)]">Загрузка…</p> : null}
          <div className="space-y-1">
            <Label htmlFor="voice">Голос</Label>
            <select
              id="voice"
              className="h-9 w-full rounded border border-[var(--border)] bg-[var(--surface)] px-2 text-sm"
              value={settings?.voiceId ?? ''}
              onChange={(e) =>
                updateSettings.mutate({
                  ...settings,
                  voiceId: e.target.value,
                })
              }
            >
              <option value="">Выберите голос</option>
              {voices?.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={settings?.avatarEnabled ?? false}
              onChange={(e) =>
                updateSettings.mutate({
                  ...settings,
                  avatarEnabled: e.target.checked,
                })
              }
            />
            Использовать аватар по портрету
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={settings?.consentGiven ?? false}
              onChange={(e) =>
                updateSettings.mutate({
                  ...settings,
                  consentGiven: e.target.checked,
                })
              }
            />
            Согласие на использование изображения и голоса
          </label>
          {updateSettings.isError ? (
            <Alert variant="error">{formatApiError(updateSettings.error)}</Alert>
          ) : null}
          <Button
            onClick={() => produce.mutate()}
            loading={produce.isPending}
            disabled={!settings?.consentGiven}
          >
            Запустить продакшн
          </Button>
          {produce.isError ? <Alert variant="error">{formatApiError(produce.error)}</Alert> : null}
          <JobProgress jobId={jobId} title="Сборка видео" />
        </CardBody>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Предпросмотр и экспорт</CardTitle>
        </CardHeader>
        <CardBody className="space-y-4">
          {artifacts?.videoUrl ? (
            <video className="aspect-video w-full rounded border border-[var(--border)]" controls src={artifacts.videoUrl}>
              <track kind="captions" />
            </video>
          ) : (
            <p className="text-sm text-[var(--muted)]">Видео появится после завершения продакшна.</p>
          )}
          {artifacts?.audioUrl ? (
            <audio className="w-full" controls src={artifacts.audioUrl}>
              <track kind="captions" />
            </audio>
          ) : null}
          <ul className="space-y-2 text-sm">
            {(['video', 'speech', 'subtitles', 'pptx', 'script'] as const).map((kind) => (
              <li key={kind}>
                <a
                  className="text-[var(--accent)] hover:underline"
                  href={artifactDownloadUrl(projectId, kind)}
                  download
                >
                  Скачать {kind.toUpperCase()}
                </a>
              </li>
            ))}
          </ul>
        </CardBody>
      </Card>
    </div>
  );
}