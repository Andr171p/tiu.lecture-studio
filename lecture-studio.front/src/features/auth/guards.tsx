import { useAuth } from '@/features/auth/AuthProvider';
import { Button } from '@/shared/ui/button';
import { Alert } from '@/shared/ui/alert';
import { Spinner } from '@/shared/ui/spinner';
import type { ReactNode } from 'react';

export function RequireAuth({ children }: { children: ReactNode }) {
  const { phase, login } = useAuth();

  if (phase.status === 'initializing') {
    return (
      <div className="flex h-full items-center justify-center gap-3 text-[var(--muted)]">
        <Spinner />
        <span>Проверка сессии…</span>
      </div>
    );
  }

  if (phase.status === 'error') {
    return (
      <div className="mx-auto max-w-md p-8">
        <Alert variant="error">{phase.message}</Alert>
        <Button className="mt-4" onClick={login}>
          Войти снова
        </Button>
      </div>
    );
  }

  if (phase.status === 'anonymous') {
    return (
      <div className="mx-auto flex max-w-md flex-col gap-4 p-8 text-center">
        <h1 className="text-xl font-semibold">Lecture Studio</h1>
        <p className="text-sm text-[var(--muted)]">
          Войдите через корпоративный аккаунт, чтобы создавать видеолекции из учебных материалов.
        </p>
        <Button onClick={login}>Войти</Button>
      </div>
    );
  }

  return children;
}