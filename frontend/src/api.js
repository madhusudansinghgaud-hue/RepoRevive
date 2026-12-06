// RepoRevive Unified API Client
// Default to a same-origin path so the Nginx/Vite proxy is used in both the
// Docker deployment and local development. Override with VITE_API_URL only when
// the API is intentionally served from a different origin.
const API_BASE = import.meta.env.VITE_API_URL || '/api/v1';

export function getToken() {
  return localStorage.getItem('reporevive_token') || sessionStorage.getItem('token') || '';
}

export function setToken(token) {
  localStorage.setItem('reporevive_token', token);
  sessionStorage.setItem('token', token);
}

export function clearToken() {
  localStorage.removeItem('reporevive_token');
  sessionStorage.removeItem('token');
}

export async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    ...(options.headers || {})
  };

  const config = {
    method: options.method || 'GET',
    headers,
    ...(options.body ? { body: JSON.stringify(options.body) } : {})
  };

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, config);
  } catch (networkError) {
    const err = new Error(
      `Cannot reach the RepoRevive API at ${API_BASE}. Make sure the backend is running and CORS allows this origin.`
    );
    err.status = 0;
    err.cause = networkError;
    throw err;
  }
  
  if (res.status === 401 && path !== '/auth/login' && path !== '/auth/register') {
    // Return unauthorized indicator
    const err = new Error('Authentication required');
    err.status = 401;
    throw err;
  }

  // Handle blob or text responses if specified
  if (options.asBlob) {
    if (!res.ok) {
      const errText = await res.text();
      throw new Error(errText || 'Download failed');
    }
    return await res.blob();
  }

  if (options.asText) {
    return await res.text();
  }

  let data;
  try {
    data = await res.json();
  } catch (e) {
    if (!res.ok) throw new Error(`Server returned HTTP ${res.status}`);
    return {};
  }

  if (!res.ok) {
    const message = typeof data.detail === 'string' 
      ? data.detail 
      : (Array.isArray(data.detail) ? data.detail.map(d => d.msg).join(', ') : JSON.stringify(data.detail || data));
    throw new Error(message || `Request failed with HTTP ${res.status}`);
  }

  return data;
}

export async function downloadFile(path, filename) {
  const blob = await request(path, { asBlob: true });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
