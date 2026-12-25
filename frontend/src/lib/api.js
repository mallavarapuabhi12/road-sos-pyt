const RAW_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');
export const API_BASE = RAW_BASE;

export function getWsUrl(path) {
  if (RAW_BASE) {
    const wsProto = RAW_BASE.startsWith('https') ? 'wss' : 'ws';
    const host = RAW_BASE.replace(/^https?:\/\//, '');
    return `${wsProto}://${host}${path}`;
  }
  const wsProto = window.location.protocol === 'https:' ? 'wss' : 'ws';
  return `${wsProto}://${window.location.host}${path}`;
}

export function getStoredTokens() {
  return {
    access: localStorage.getItem('roadsos_access_token'),
    refresh: localStorage.getItem('roadsos_refresh_token'),
  };
}

export function setStoredTokens(access, refresh) {
  if (access) localStorage.setItem('roadsos_access_token', access);
  if (refresh) localStorage.setItem('roadsos_refresh_token', refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem('roadsos_access_token');
  localStorage.removeItem('roadsos_refresh_token');
}

async function tryRefresh() {
  const { refresh } = getStoredTokens();
  if (!refresh) return false;
  try {
    const res = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!res.ok) return false;
    const data = await res.json();
    setStoredTokens(data.access_token, data.refresh_token);
    return true;
  } catch {
    return false;
  }
}

export async function apiRequest(path, options = {}, retry = true) {
  const { access } = getStoredTokens();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (access) {
    headers.Authorization = `Bearer ${access}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && retry && !path.includes('/auth/login') && !path.includes('/auth/refresh')) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      return apiRequest(path, options, false);
    }
    clearStoredTokens();
  }

  if (res.status === 204) {
    return null;
  }

  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }

  if (!res.ok) {
    const msg =
      (data && (data.message || data.detail)) ||
      `Request failed (${res.status})`;
    const err = new Error(typeof msg === 'string' ? msg : 'Request failed');
    err.status = res.status;
    err.payload = data;
    throw err;
  }

  return data;
}
