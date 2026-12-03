import type { EntryDetail, EntryListItem, EntryPayload, User } from '../types';

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export const UNAUTHORIZED_EVENT = 'vault:unauthorized';

function errorMessage(data: unknown, fallback: string): string {
  if (!data || typeof data !== 'object' || !('detail' in data)) return fallback;
  const detail = (data as { detail: unknown }).detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => (item && typeof item === 'object' && 'msg' in item ? String(item.msg) : ''))
      .filter(Boolean)
      .join('; ') || fallback;
  }
  return fallback;
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (response.status === 204) return undefined as T;

  const data: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    // A 401 on any call except login means the session expired or was revoked.
    if (response.status === 401 && !path.startsWith('/api/auth/login')) {
      window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
    }
    throw new ApiError(response.status, errorMessage(data, 'Request failed. Please try again.'));
  }
  return data as T;
}

export const api = {
  register: (username: string, password: string) =>
    request<User>('POST', '/api/auth/register', { username, password }),
  login: (username: string, password: string) =>
    request<User>('POST', '/api/auth/login', { username, password }),
  logout: () => request<void>('POST', '/api/auth/logout'),
  me: () => request<User>('GET', '/api/auth/me'),

  listEntries: (q?: string) =>
    request<EntryListItem[]>('GET', `/api/entries${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  getEntry: (id: number) => request<EntryDetail>('GET', `/api/entries/${id}`),
  revealPassword: (id: number) => request<{ password: string }>('GET', `/api/entries/${id}/password`),
  createEntry: (payload: EntryPayload) => request<EntryDetail>('POST', '/api/entries', payload),
  updateEntry: (id: number, payload: EntryPayload) =>
    request<EntryDetail>('PUT', `/api/entries/${id}`, payload),
  deleteEntry: (id: number) => request<void>('DELETE', `/api/entries/${id}`),
};
