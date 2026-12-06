import { useSaveSlide } from '@/features/authoring/presentation/queries';
import type { SlideSpec } from '@/features/authoring/presentation/types';
import { useEffect, useRef, useState } from 'react';

export type SaveState = 'idle' | 'dirty' | 'saving' | 'saved' | 'error';

export function useSlideAutosave(
  projectId: string,
  slide: SlideSpec | undefined,
  draft: Partial<SlideSpec>,
) {
  const { mutate } = useSaveSlide(projectId);
  const [saveState, setSaveState] = useState<SaveState>('idle');
  const timerRef = useRef<number | null>(null);
  const draftKey = JSON.stringify(draft);

  useEffect(() => {
    const version = slide?.version;
    if (!slide || version == null) {
      return;
    }

    setSaveState('dirty');

    if (timerRef.current) {
      window.clearTimeout(timerRef.current);
    }

    timerRef.current = window.setTimeout(() => {
      setSaveState('saving');
      const patch = JSON.parse(draftKey) as Partial<SlideSpec>;
      const merged: SlideSpec = {
        ...slide,
        title: patch.title ?? slide.title,
        speakerNotes: patch.speakerNotes ?? slide.speakerNotes,
        spokenText: patch.spokenText ?? slide.spokenText,
      };
      mutate(
        {
          slideId: slide.id,
          version,
          slide: merged,
        },
        {
          onSuccess: () => setSaveState('saved'),
          onError: () => setSaveState('error'),
        },
      );
    }, 800);

    return () => {
      if (timerRef.current) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, [draftKey, mutate, slide]);

  return { saveState };
}