import { apiBaseUrl } from '@/shared/config/env';
import { ApiError, type ApiErrorBody } from '@/shared/api/errors';

export type TokenProvider = () => Promise<string | null>;

let tokenProvider: TokenProvider = async () => null;

export function setAccessTokenProvider(provider: TokenProvider): void {
  tokenProvider = provider;
}

export type RequestOptions = Readonly<{
  signal?: AbortSignal;
  headers?: Record<string, string>;
  skipAuth?: boolean;
}>;

function resolveUrl(path: string): string {
  if (path.startsWith('http://') || path.startsWith('https://')) {
    return path;
  }
  const base = apiBaseUrl();
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return base ? `${base}${normalized}` : normalized;
}

async function parseErrorBody(response: Response): Promise<ApiErrorBody | undefined> {
  const contentType = response.headers.get('content-type') ?? '';
  if (!contentType.includes('application/json')) {
    return undefined;
  }
  try {
    return (await response.json()) as ApiErrorBody;
  } catch {
    return undefined;
  }
}

async function buildHeaders(
  initHeaders: Record<string, string> | undefined,
  skipAuth: boolean,
  options: { isFormData: boolean; jsonBody: boolean },
): Promise<Headers> {
  const headers = new Headers(initHeaders);

  if (options.jsonBody && !options.isFormData && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  if (!skipAuth) {
    const token = await tokenProvider();
    if (token) {
      headers.set('Authorization', `Bearer ${token}`);
    }
  }

  return headers;
}

function raiseForStatus(response: Response, errorBody: ApiErrorBody | undefined): never {
  const message =
    response.status === 401
      ? 'Требуется авторизация'
      : response.status === 403
        ? 'Доступ запрещён'
        : response.status === 404
          ? 'Ресурс не найден'
          : response.status === 409
            ? 'Конфликт версии'
            : `Ошибка запроса (${response.status})`;
  throw new ApiError(response.status, message, errorBody);
}

async function apiRequest<T>(
  method: string,
  path: string,
  body?: unknown,
  options: RequestOptions = {},
): Promise<T> {
  const isFormData = body instanceof FormData;
  const headers = await buildHeaders(options.headers, options.skipAuth ?? false, {
    isFormData,
    jsonBody: body !== undefined && !isFormData,
  });

  const response = await fetch(resolveUrl(path), {
    method,
    headers,
    body: isFormData ? body : body !== undefined ? JSON.stringify(body) : undefined,
    signal: options.signal,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  if (!response.ok) {
    raiseForStatus(response, await parseErrorBody(response));
  }

  if (response.status === 202) {
    return (await response.json()) as T;
  }

  const contentType = response.headers.get('content-type') ?? '';
  if (contentType.includes('application/json')) {
    return (await response.json()) as T;
  }

  return undefined as T;
}

async function apiRequestBlob(
  path: string,
  options: RequestOptions = {},
): Promise<Blob> {
  const headers = await buildHeaders(options.headers, options.skipAuth ?? false, {
    isFormData: false,
    jsonBody: false,
  });
  const response = await fetch(resolveUrl(path), {
    method: 'GET',
    headers,
    signal: options.signal,
  });
  if (!response.ok) {
    raiseForStatus(response, await parseErrorBody(response));
  }
  return response.blob();
}

export const http = {
  get: <T>(path: string, options?: RequestOptions) => apiRequest<T>('GET', path, undefined, options),
  getBlob: (path: string, options?: RequestOptions) => apiRequestBlob(path, options),
  post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    apiRequest<T>('POST', path, body, options),
  patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    apiRequest<T>('PATCH', path, body, options),
  put: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    apiRequest<T>('PUT', path, body, options),
  delete: <T>(path: string, options?: RequestOptions) =>
    apiRequest<T>('DELETE', path, undefined, options),
};