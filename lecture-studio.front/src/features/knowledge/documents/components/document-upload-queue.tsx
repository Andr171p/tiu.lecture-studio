import {
  useProjectDocuments,
  useUploadProjectDocument,
} from '@/features/projects/queries';
import { Button } from '@/shared/ui/button';
import { Alert } from '@/shared/ui/alert';
import { Spinner } from '@/shared/ui/spinner';
import { formatApiError } from '@/shared/api/errors';
import { FileText, Upload } from 'lucide-react';
import { useRef, useState } from 'react';

type QueueItem = Readonly<{
  id: string;
  name: string;
  status: 'uploading' | 'error';
  error?: string;
}>;

export function DocumentUploadQueue({ projectId }: { projectId: string }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const upload = useUploadProjectDocument(projectId);
  const { data: documents, isLoading, isError, error } = useProjectDocuments(projectId);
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
        setItems((prev) => prev.filter((item) => item.id !== id));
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

      {isLoading ? (
        <div className="flex items-center gap-2 text-sm text-[var(--muted)]">
          <Spinner className="size-4" />
          Загрузка списка материалов…
        </div>
      ) : null}

      {isError ? <Alert variant="error">{formatApiError(error)}</Alert> : null}

      {documents?.length ? (
        <ul className="space-y-2 text-sm">
          {documents.map((doc) => (
            <li
              key={doc.id}
              className="flex items-start gap-2 rounded border border-[var(--border)] px-3 py-2"
            >
              <FileText className="mt-0.5 size-4 shrink-0 text-[var(--accent)]" aria-hidden />
              <div className="min-w-0">
                <p className="truncate font-medium">{doc.filename}</p>
                <p className="text-[var(--muted)]">{doc.contentType}</p>
              </div>
            </li>
          ))}
        </ul>
      ) : !isLoading ? (
        <p className="text-sm text-[var(--muted)]">PDF, DOCX, PPTX или TXT — до начала анализа.</p>
      ) : null}

      {items.length ? (
        <ul className="space-y-2 text-sm">
          {items.map((item) => (
            <li key={item.id} className="flex flex-col gap-1 rounded border border-[var(--border)] px-3 py-2">
              <span className="font-medium">{item.name}</span>
              <span className="text-[var(--muted)]">
                {item.status === 'uploading' && 'Загрузка…'}
                {item.status === 'error' && 'Ошибка'}
              </span>
              {item.error ? <Alert variant="error">{item.error}</Alert> : null}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
