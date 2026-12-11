export interface FrontendConfig {
  appName: string;
  apiBaseUrl: string;
  useMockData: boolean;
  requestTimeoutMs: number;
}

function parseBoolean(raw: unknown, fallback: boolean): boolean {
  if (typeof raw !== 'string') {
    return fallback;
  }
  const normalized = raw.trim().toLowerCase();
  if (normalized === 'true' || normalized === '1') return true;
  if (normalized === 'false' || normalized === '0') return false;
  return fallback;
}

export const env: FrontendConfig = {
  appName: (import.meta.env.VITE_APP_NAME as string | undefined)?.trim() || 'HK LearnMate',
  apiBaseUrl:
    (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim() ||
    'http://localhost:8000/api/v1',
  useMockData: parseBoolean(import.meta.env.VITE_USE_MOCK_DATA, true),
  requestTimeoutMs: 12000,
};
