import { downloadArtifact } from '@/features/artifacts/lib';
import { JobProgress } from '@/features/jobs';
import { workflowsApi } from '@/features/jobs/api';
import { useJob } from '@/features/jobs/queries';
import {
  productionKeys,
  useArtifactObjectUrl,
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
import { Spinner } from '@/shared/ui/spinner';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useEffect, useMemo, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';

const DOWNLOAD_KINDS = [
  { kind: 'video', label: 'Видео (MP4)' },
  { kind: 'speech', label: 'Озвучка (WAV)' },
  { kind: 'subtitles', label: 'Субтитры (SRT)' },
  { kind: 'pptx', label: 'Презентация (PPTX)' },
  { kind: 'script', label: 'Сценарий (MD)' },
] as const;

export function ProjectProductionPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = id ?? '';
  const queryClient = useQueryClient();
  const { data: settings, isLoading } = useProductionSettings(projectId);
  const { data: voices } = useProductionVoices(projectId);
  const updateSettings = useUpdateProductionSettings(projectId);
  const [jobId, setJobId] = useState<string | undefined>();
  const [downloadingKind, setDownloadingKind] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const refreshedForJob = useRef<string | null>(null);

  const { data: artifacts, refetch: refetchArtifacts } = useProductionArtifacts(projectId);
  const { data: job } = useJob(jobId);

  const availableKinds = useMemo(
    () => new Set(artifacts?.items.map((item) => item.kind) ?? []),
    [artifacts],
  );

  const video = useArtifactObjectUrl(
    projectId,
    'video',
    Boolean(artifacts?.hasVideo),
    artifacts?.videoVersion,
  );
  const audio = useArtifactObjectUrl(
    projectId,
    availableKinds.has('speech') ? 'speech' : 'audio',
    Boolean(artifacts?.hasAudio),
    artifacts?.audioVersion,
  );

  useEffect(() => {
    if (!jobId || job?.status !== 'completed') {
      return;
    }
    if (refreshedForJob.current === jobId) {
      return;
    }
    refreshedForJob.current = jobId;
    void (async () => {
      await queryClient.invalidateQueries({ queryKey: productionKeys.artifacts(projectId) });
      await refetchArtifacts();
    })();
  }, [job?.status, jobId, projectId, queryClient, refetchArtifacts]);

  const produce = useMutation({
    mutationFn: () => workflowsApi.produce(projectId),
    onSuccess: async (res) => {
      refreshedForJob.current = null;
      setJobId(res.jobId);
      await queryClient.invalidateQueries({ queryKey: productionKeys.artifacts(projectId) });
    },
  });

  async function handleDownload(kind: string) {
    setDownloadError(null);
    setDownloadingKind(kind);
    try {
      await downloadArtifact(projectId, kind);
    } catch (error) {
      setDownloadError(formatApiError(error));
    } finally {
      setDownloadingKind(null);
    }
  }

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
          {settings?.avatarEnabled ? (
            <p className="text-xs text-[var(--muted)]">
              Нужен портрет, загруженный на этапе Setup. Аватар появится в правом нижнем углу итогового видео.
            </p>
          ) : null}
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
          {video.isLoading ? (
            <div className="flex aspect-video w-full items-center justify-center gap-2 rounded border border-[var(--border)] text-sm text-[var(--muted)]">
              <Spinner className="size-4" />
              Загрузка видео…
            </div>
          ) : null}
          {video.url ? (
            <video
              key={video.url}
              className="aspect-video w-full rounded border border-[var(--border)] bg-black"
              controls
              preload="metadata"
              src={video.url}
            >
              <track kind="captions" />
            </video>
          ) : null}
          {!video.isLoading && !video.url ? (
            <p className="text-sm text-[var(--muted)]">
              {video.isError
                ? 'Не удалось загрузить видео для предпросмотра.'
                : 'Видео появится после завершения продакшна.'}
            </p>
          ) : null}

          {audio.url ? (
            <audio key={audio.url} className="w-full" controls preload="metadata" src={audio.url}>
              <track kind="captions" />
            </audio>
          ) : null}

          {downloadError ? <Alert variant="error">{downloadError}</Alert> : null}

          <div className="flex flex-wrap gap-2">
            <Button
              variant="secondary"
              onClick={() => {
                void (async () => {
                  await queryClient.invalidateQueries({ queryKey: productionKeys.artifacts(projectId) });
                  await refetchArtifacts();
                })();
              }}
            >
              Обновить предпросмотр
            </Button>
          </div>

          <ul className="space-y-2 text-sm">
            {DOWNLOAD_KINDS.map(({ kind, label }) => {
              const available = availableKinds.has(kind) || (kind === 'speech' && availableKinds.has('audio'));
              return (
                <li key={kind}>
                  <button
                    type="button"
                    className="text-[var(--accent)] hover:underline disabled:cursor-not-allowed disabled:opacity-40"
                    disabled={!available || downloadingKind === kind}
                    onClick={() => void handleDownload(kind === 'speech' && !availableKinds.has('speech') ? 'audio' : kind)}
                  >
                    {downloadingKind === kind ? 'Скачивание…' : `Скачать ${label}`}
                  </button>
                </li>
              );
            })}
          </ul>
        </CardBody>
      </Card>
    </div>
  );
}
