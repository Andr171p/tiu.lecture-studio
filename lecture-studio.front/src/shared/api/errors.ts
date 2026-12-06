export type ApiErrorBody = Readonly<{
  detail?: string | readonly { msg: string; loc?: readonly string[] }[];
  message?: string;
}>;

export class ApiError extends Error {
  readonly status: number;
  readonly body: ApiErrorBody | undefined;

  constructor(status: number, message: string, body?: ApiErrorBody) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

export function formatApiError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.body?.detail) {
      if (typeof error.body.detail === 'string') {
        return error.body.detail;
      }
      return error.body.detail.map((d) => d.msg).join('; ');
    }
    return error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return 'Неизвестная ошибка';
}