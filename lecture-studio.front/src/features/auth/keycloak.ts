import Keycloak from 'keycloak-js';
import { env } from '@/shared/config/env';

let instance: Keycloak | null = null;
let initPromise: Promise<boolean> | null = null;
let refreshInFlight: Promise<boolean> | null = null;

export function getKeycloak(): Keycloak {
  if (!instance) {
    instance = new Keycloak({
      url: env.VITE_KEYCLOAK_URL,
      realm: env.VITE_KEYCLOAK_REALM,
      clientId: env.VITE_KEYCLOAK_CLIENT_ID,
    });
  }
  return instance;
}

export async function initKeycloak(): Promise<boolean> {
  const kc = getKeycloak();
  if (!initPromise) {
    initPromise = kc.init({
      onLoad: 'check-sso',
      pkceMethod: 'S256',
      checkLoginIframe: false,
    });
  }
  return initPromise;
}

export async function ensureAccessToken(minValidity = 30): Promise<string | null> {
  const kc = getKeycloak();
  if (!kc.authenticated) {
    return null;
  }

  if (!refreshInFlight) {
    refreshInFlight = kc.updateToken(minValidity).finally(() => {
      refreshInFlight = null;
    });
  }

  const refreshed = await refreshInFlight;
  if (!refreshed && !kc.token) {
    return null;
  }
  return kc.token ?? null;
}

export function login(): void {
  void getKeycloak().login({ redirectUri: window.location.href });
}

export function logout(): void {
  void getKeycloak().logout({ redirectUri: window.location.origin });
}