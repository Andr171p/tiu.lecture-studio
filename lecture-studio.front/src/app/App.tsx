import { AppProviders } from '@/app/providers';
import { router } from '@/app/router';
import { Spinner } from '@/shared/ui/spinner';
import { Suspense } from 'react';
import { RouterProvider } from 'react-router-dom';

export function App() {
  return (
    <AppProviders>
      <Suspense
        fallback={
          <div className="flex h-full items-center justify-center gap-2 text-[var(--muted)]">
            <Spinner />
            Загрузка…
          </div>
        }
      >
        <RouterProvider router={router} />
      </Suspense>
    </AppProviders>
  );
}