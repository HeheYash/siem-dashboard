const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

function authHeaders() {
  const token = localStorage.getItem('siem_token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...authHeaders(),
      ...options.headers,
    },
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail || `Request failed: ${res.status}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

export async function login(username, password) {
  const form = new URLSearchParams();
  form.append('username', username);
  form.append('password', password);
  const res = await fetch(`${API_BASE}/auth/token`, { method: 'POST', body: form });
  if (!res.ok) throw new Error('Invalid credentials');
  const data = await res.json();
  localStorage.setItem('siem_token', data.access_token);
  return data;
}

export function logout() {
  localStorage.removeItem('siem_token');
}

export function isAuthenticated() {
  return !!localStorage.getItem('siem_token');
}

export const getStats = () => request('/stats');
export const getTimeline = (hours = 24, bucketMinutes = 60) =>
  request(`/stats/timeline?hours=${hours}&bucket_minutes=${bucketMinutes}`);
export const getEvents = (params = {}) => {
  const qs = new URLSearchParams(params).toString();
  return request(`/events${qs ? `?${qs}` : ''}`);
};
export const getAlerts = (params = {}) => {
  const qs = new URLSearchParams(params).toString();
  return request(`/alerts${qs ? `?${qs}` : ''}`);
};
export const acknowledgeAlert = (id) =>
  request(`/alerts/${id}/acknowledge`, { method: 'POST' });
export const runCorrelationNow = () =>
  request('/alerts/run-correlation', { method: 'POST' });
export const ingestLogFile = (file, sourceName) => {
  const form = new FormData();
  form.append('file', file);
  return request(`/ingest/file?source_name=${encodeURIComponent(sourceName)}`, {
    method: 'POST',
    body: form,
  });
};
