import { useAuth } from '@/features/auth';
import { Button } from '@/shared/ui/button';
import { GraduationCap, LogOut } from 'lucide-react';
import { Link, Outlet } from 'react-router-dom';

export function AppShell() {
  const { phase, logout } = useAuth();
  const email =
    phase.status === 'authenticated'
      ? (phase.auth.user?.email ?? phase.auth.user?.id ?? phase.auth.id)
      : null;

  return (
    <div className="flex min-h-full flex-col">
      <header className="border-b border-[var(--border)] bg-[var(--surface)]">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-4 px-4">
          <Link to="/projects" className="flex items-center gap-2 font-semibold text-[var(--foreground)]">
            <GraduationCap className="size-5 text-[var(--accent)]" aria-hidden />
            Lecture Studio
          </Link>
          <div className="flex items-center gap-3 text-sm text-[var(--muted)]">
            {email ? <span className="hidden sm:inline">{email}</span> : null}
            {phase.status === 'authenticated' ? (
              <Button variant="ghost" size="sm" onClick={logout} aria-label="Выйти">
                <LogOut className="size-4" aria-hidden />
                Выйти
              </Button>
            ) : null}
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}