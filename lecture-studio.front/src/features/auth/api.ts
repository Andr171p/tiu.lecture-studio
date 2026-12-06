import { http } from '@/shared/api/client';
import type { Auth } from '@/features/auth/types';

export async function fetchAuthMe(signal?: AbortSignal): Promise<Auth> {
  return http.get<Auth>('/api/v1/auth/me', { signal });
}