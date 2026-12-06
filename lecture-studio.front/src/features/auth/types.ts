export type User = Readonly<{
  id: string;
  email: string | null;
  roles: readonly string[];
}>;

export type Auth =
  | Readonly<{ id: string; type: 'user' | 'admin'; user: User }>
  | Readonly<{ id: string; type: 'client'; user: null }>;

export type AuthUser = Extract<Auth, { user: User }>;

export type AuthPhase =
  | { status: 'initializing' }
  | { status: 'authenticated'; auth: AuthUser }
  | { status: 'anonymous' }
  | { status: 'error'; message: string };