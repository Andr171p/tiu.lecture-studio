import { apiBaseUrl } from '@/shared/config/env';
import type { TokenProvider } from '@/shared/api/client';

export type SseMessageHandler = (event: SseEvent) => void;

export type SseEvent = Readonly<{
  id?: string;
  event: string;
  data: string;
}>;

export type SseSubscription = Readonly<{
  close: () => void;
}>;

function resolveUrl(path: string): string {
  const base = apiBaseUrl();
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return base ? `${base}${normalized}` : normalized;
}

function parseSseChunk(buffer: string): { events: SseEvent[]; rest: string } {
  const events: SseEvent[] = [];
  const parts = buffer.split('\n\n');
  const rest = parts.pop() ?? '';

  for (const part of parts) {
    if (!part.trim()) {
      continue;
    }
    let id: string | undefined;
    let event = 'message';
  let dataLines: string[] = [];

    for (const line of part.split('\n')) {
      if (line.startsWith('id:')) {
        id = line.slice(3).trim();
      } else if (line.startsWith('event:')) {
        event = line.slice(6).trim();
      } else if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trimStart());
      } else if (line.startsWith(':')) {
        // comment / heartbeat
      }
    }

    events.push({ id, event, data: dataLines.join('\n') });
  }

  return { events, rest };
}

export async function subscribeSse(
  path: string,
  tokenProvider: TokenProvider,
  onEvent: SseMessageHandler,
  signal: AbortSignal,
  lastEventId?: string,
): Promise<SseSubscription> {
  const local = new AbortController();

  const isAborted = () => signal.aborted || local.signal.aborted;

  const run = async () => {
    const headers: Record<string, string> = {
      Accept: 'text/event-stream',
    };
    const token = await tokenProvider();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    if (lastEventId) {
      headers['Last-Event-ID'] = lastEventId;
    }

    while (!isAborted()) {
      try {
        const response = await fetch(resolveUrl(path), {
          headers,
          signal: signal.aborted ? signal : local.signal,
        });

        if (!response.ok || !response.body) {
          await sleep(2000, signal.aborted ? signal : local.signal);
          continue;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (!isAborted()) {
          const { done, value } = await reader.read();
          if (done) {
            break;
          }
          buffer += decoder.decode(value, { stream: true });
          const parsed = parseSseChunk(buffer);
          buffer = parsed.rest;

          for (const event of parsed.events) {
            if (event.id) {
              headers['Last-Event-ID'] = event.id;
            }
            onEvent(event);
          }
        }
      } catch (err) {
        if (isAborted()) {
          return;
        }
        void err;
      }

      await sleep(1500, signal.aborted ? signal : local.signal);
    }
  };

  signal.addEventListener('abort', () => local.abort());
  void run();

  return {
    close: () => local.abort(),
  };
}

function sleep(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      reject(new DOMException('Aborted', 'AbortError'));
      return;
    }
    const id = window.setTimeout(() => {
      signal.removeEventListener('abort', onAbort);
      resolve();
    }, ms);
    const onAbort = () => {
      window.clearTimeout(id);
      reject(new DOMException('Aborted', 'AbortError'));
    };
    signal.addEventListener('abort', onAbort);
  });
}