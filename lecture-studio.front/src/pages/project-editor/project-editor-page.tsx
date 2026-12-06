import { useSlideAutosave } from '@/features/authoring/presentation/hooks/use-slide-autosave';
import { presentationApi } from '@/features/authoring/presentation/api';
import { usePresentation, usePresentationThemes } from '@/features/authoring/presentation/queries';
import type { SlideSpec } from '@/features/authoring/presentation/types';
import { apiBaseUrl } from '@/shared/config/env';
import { Badge } from '@/shared/ui/badge';
import { Card } from '@/shared/ui/card';
import { Input } from '@/shared/ui/input';
import { Label } from '@/shared/ui/label';
import { Tabs, TabList, TabPanel, TabTrigger } from '@/shared/ui/tabs';
import { Textarea } from '@/shared/ui/textarea';
import { Spinner } from '@/shared/ui/spinner';
import { Alert } from '@/shared/ui/alert';
import { useEffect, useMemo, useState } from 'react';
import { useParams } from 'react-router-dom';

function exportHref(path: string): string {
  const base = apiBaseUrl();
  return base ? `${base}${path}` : path;
}

const saveLabels = {
  idle: 'Без изменений',
  dirty: 'Есть изменения',
  saving: 'Сохранение…',
  saved: 'Сохранено',
  error: 'Ошибка сохранения',
} as const;

export function ProjectEditorPage() {
  const { id } = useParams<{ id: string }>();
  const projectId = id ?? '';
  const { data: presentation, isLoading, isError } = usePresentation(projectId);
  const { data: themes } = usePresentationThemes(projectId);

  const slides = useMemo(() => [...(presentation?.slides ?? [])], [presentation?.slides]);
  const [selectedId, setSelectedId] = useState<string | undefined>();
  const [draft, setDraft] = useState<Partial<SlideSpec>>({});

  const selected = slides.find((s) => s.id === selectedId) ?? slides[0];

  useEffect(() => {
    if (selected && selectedId !== selected.id) {
      setSelectedId(selected.id);
    }
  }, [selected, selectedId]);

  useEffect(() => {
    if (selected) {
      setDraft({
        title: selected.title,
        spokenText: selected.spokenText ?? '',
        speakerNotes: selected.speakerNotes ?? '',
      });
    }
  }, [selected]);

  const { saveState } = useSlideAutosave(projectId, selected, draft);

  const themeLabel =
    themes?.find((t) => t.id === presentation?.themeId)?.name ?? presentation?.themeId ?? '—';

  if (!projectId) {
    return null;
  }

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 text-[var(--muted)]">
        <Spinner className="size-4" />
        Загрузка презентации…
      </div>
    );
  }

  if (isError) {
    return <Alert variant="error">Не удалось загрузить презентацию</Alert>;
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm text-[var(--muted)]">
          <span>Тема слайдов:</span>
          <span className="font-medium text-[var(--text)]">{themeLabel}</span>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <a
            className="text-sm text-[var(--accent)]"
            href={exportHref(presentationApi.pptxExportPath(projectId))}
          >
            PPTX
          </a>
          <a
            className="text-sm text-[var(--accent)]"
            href={exportHref(`/api/v1/projects/${projectId}/authoring/presentation/export/pdf`)}
          >
            PDF
          </a>
          <a
            className="text-sm text-[var(--accent)]"
            href={exportHref(`/api/v1/projects/${projectId}/authoring/presentation/export/script`)}
          >
            Сценарий
          </a>
          <Badge tone={saveState === 'error' ? 'danger' : saveState === 'saved' ? 'success' : 'accent'}>
            {saveLabels[saveState]}
          </Badge>
        </div>
      </div>

      <div className="grid min-h-[560px] grid-cols-1 gap-3 lg:grid-cols-[220px_1fr_280px]">
        <Card className="overflow-hidden p-2">
          <p className="mb-2 px-2 text-xs font-medium uppercase text-[var(--muted)]">Слайды</p>
          <ul className="space-y-1 overflow-y-auto">
            {slides.map((slide, index) => (
              <li key={slide.id}>
                <button
                  type="button"
                  className={`w-full rounded px-2 py-2 text-left text-sm ${
                    selected?.id === slide.id
                      ? 'bg-[var(--accent-muted)] text-[var(--accent)]'
                      : 'hover:bg-[var(--background)]'
                  }`}
                  onClick={() => setSelectedId(slide.id)}
                >
                  <span className="text-xs text-[var(--muted)]">{index + 1}.</span> {slide.title}
                </button>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="flex items-center justify-center bg-[var(--background)] p-4">
          <div
            className="aspect-video w-full max-w-3xl rounded border border-[var(--border)] bg-[var(--surface)] p-6 shadow-sm"
            aria-label="Предпросмотр слайда 16:9"
          >
            <h2 className="text-2xl font-semibold leading-tight">{selected?.title ?? 'Слайд'}</h2>
            {selected?.bullets?.length ? (
              <ul className="mt-4 list-disc space-y-1 pl-5 text-sm">
                {selected.bullets.map((bullet) => (
                  <li key={bullet}>{bullet}</li>
                ))}
              </ul>
            ) : (
              <p className="mt-4 text-sm text-[var(--muted)]">Черновой предпросмотр</p>
            )}
          </div>
        </Card>

        <Card className="flex min-h-0 flex-col p-0">
          <Tabs defaultValue="script" className="min-h-0 flex-1">
            <TabList className="px-2">
              <TabTrigger value="script">Сценарий</TabTrigger>
              <TabTrigger value="notes">Заметки</TabTrigger>
            </TabList>
            <TabPanel value="script" className="p-3">
              <Label htmlFor="script" className="sr-only">
                Сценарий (озвучка)
              </Label>
              <Textarea
                id="script"
                className="min-h-[320px]"
                value={(draft.spokenText as string | undefined) ?? ''}
                onChange={(e) => setDraft((d) => ({ ...d, spokenText: e.target.value }))}
              />
            </TabPanel>
            <TabPanel value="notes" className="p-3">
              <Label htmlFor="notes" className="sr-only">
                Заметки докладчика
              </Label>
              <Textarea
                id="notes"
                className="min-h-[320px]"
                value={(draft.speakerNotes as string | undefined) ?? ''}
                onChange={(e) => setDraft((d) => ({ ...d, speakerNotes: e.target.value }))}
              />
            </TabPanel>
          </Tabs>
          <div className="border-t border-[var(--border)] p-3">
            <Label htmlFor="slide-title">Заголовок слайда</Label>
            <Input
              id="slide-title"
              className="mt-1"
              value={(draft.title as string | undefined) ?? ''}
              onChange={(e) => setDraft((d) => ({ ...d, title: e.target.value }))}
            />
          </div>
        </Card>
      </div>

      {!slides.length ? (
        <p className="text-sm text-[var(--muted)]">
          Слайды появятся после генерации лекции на этапе анализа.
        </p>
      ) : null}
    </div>
  );
}