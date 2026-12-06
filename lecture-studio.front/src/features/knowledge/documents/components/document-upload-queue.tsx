import { useUploadProjectDocument } from '@/features/projects/queries';
import { Button } from '@/shared/ui/button';
import { Alert } from '@/shared/ui/alert';
import { formatApiError } from '@/shared/api/errors';
import { Upload } from 'lucide-react';
import { useRef, useState } from 'react';

type QueueItem = Readonly<{
  id: string;
  name: string;
  status: 'pending' | 'uploading' | 'done' | 'error';
  error?: string;
}>;

export function DocumentUploadQueue({ projectId }: { projectId: string }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const upload = useUploadProjectDocument(projectId);
  const [items, setItems] = useState<QueueItem[]>([]);

  const handleFiles = async (files: FileList | null) => {
    if (!files?.length) {
      return;
    }

    for (const file of Array.from(files)) {
      const id = crypto.randomUUID();
      setItems((prev) => [...prev, { id, name: file.name, status: 'uploading' }]);
      try {
        await upload.mutateAsync(file);
        setItems((prev) =>
          prev.map((item) => (item.id === id ? { ...item, status: 'done' } : item)),
        );
      } catch (err) {
        setItems((prev) =>
          prev.map((item) =>
            item.id === id ? { ...item, status: 'error', error: formatApiError(err) } : item,
          ),
        );
      }
    }
  };

  return (
    <div className="space-y-3">
      <input
        ref={inputRef}
        type="file"
        className="hidden"
        multiple
        accept=".pdf,.docx,.pptx,.txt"
        onChange={(e) => {
          void handleFiles(e.target.files);
          e.target.value = '';
        }}
      />
      <Button variant="secondary" onClick={() => inputRef.current?.click()}>
        <Upload className="size-4" aria-hidden />
        Загрузить документы
      </Button>
      {items.length ? (
        <ul className="space-y-2 text-sm">
          {items.map((item) => (
            <li key={item.id} className="flex flex-col gap-1 rounded border border-[var(--border)] px-3 py-2">
              <span className="font-medium">{item.name}</span>
              <span className="text-[var(--muted)]">
                {item.status === 'uploading' && 'Загрузка…'}
                {item.status === 'done' && 'Готово'}
                {item.status === 'error' && 'Ошибка'}
              </span>
              {item.error ? <Alert variant="error">{item.error}</Alert> : null}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-[var(--muted)]">PDF, DOCX, PPTX или TXT — до начала анализа.</p>
      )}
    </div>
  );
}