import { fetchAuthMe } from '@/features/auth/api';
import { ensureAccessToken, initKeycloak, login, logout } from '@/features/auth/keycloak';
import type { AuthPhase, AuthUser } from '@/features/auth/types';
import { setAccessTokenProvider } from '@/shared/api/client';
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

type AuthContextValue = Readonly<{
  phase: AuthPhase;
  login: () => void;
  logout: () => void;
}>;

const AuthContext = createContext<AuthContextValue | null>(null);

function isAuthUser(auth: { type?: string; user: unknown }): auth is AuthUser {
  return (auth.type === 'user' || auth.type === 'admin') && auth.user != null && typeof auth.user === 'object';}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [phase, setPhase] = useState<AuthPhase>({ status: 'initializing' });

  useEffect(() => {
    setAccessTokenProvider(() => ensureAccessToken(30));
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    const bootstrap = async () => {
      try {
        const authenticated = await initKeycloak();
        if (!authenticated) {
          setPhase({ status: 'anonymous' });
          return;
        }

        const auth = await fetchAuthMe(controller.signal);
        if (!isAuthUser(auth)) {
          setPhase({ status: 'error', message: 'Вход преподавателя недоступен для этого клиента' });
          return;
        }

        setPhase({ status: 'authenticated', auth });
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Ошибка авторизации';
        setPhase({ status: 'error', message });
      }
    };

    void bootstrap();

    return () => controller.abort();
  }, []);

  const handleLogout = useCallback(() => {
    logout();
    setPhase({ status: 'anonymous' });
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      phase,
      login,
      logout: handleLogout,
    }),
    [phase, handleLogout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return ctx;
}