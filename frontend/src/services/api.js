// Centralized API configuration.
// Set VITE_API_BASE_URL in the Netlify environment (build time) to the FastAPI
// backend origin, for example https://hireflow-ai-ri0w.onrender.com
// The local FastAPI fallback is only used by the Vite dev server, never in production builds.
const LOCAL_DEV_API_URL = 'http://127.0.0.1:8000';

function resolveApiBaseUrl() {
  const configured = (import.meta.env.VITE_API_BASE_URL || '').trim();
  if (configured) return configured.replace(/\/+$/, '');
  if (import.meta.env.DEV) return LOCAL_DEV_API_URL;
  // eslint-disable-next-line no-console
  console.error('VITE_API_BASE_URL is not set. API requests cannot reach the backend.');
  return '';
}

export const API_BASE_URL = resolveApiBaseUrl();

// Free Render instances sleep when idle and can take up to a minute to wake up,
// so requests get a generous timeout instead of failing after a few seconds.
const DEFAULT_TIMEOUT_MS = 70000;
const AI_TIMEOUT_MS = 120000;

export const TOKEN_STORAGE_KEY = 'hireflow_access_token';
export const USER_STORAGE_KEY = 'hireflow_user';
export const UNAUTHORIZED_EVENT = 'hireflow:unauthorized';

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function getAuthHeaders() {
  const token = sessionStorage.getItem(TOKEN_STORAGE_KEY);
  return token ? { Authorization: `Bearer ${token}` } : {};
}

function extractDetail(body) {
  if (!body || body.detail === undefined || body.detail === null) return '';
  if (Array.isArray(body.detail)) {
    return body.detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc.filter((part) => part !== 'body').join('.') : '';
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join(', ');
  }
  return typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
}

function friendlyStatusMessage(status, detail) {
  if (status === 503 && /DATABASE_URL/i.test(detail)) {
    return 'The server cannot reach its database right now. Please try again later or contact the administrator.';
  }
  if (detail) return detail;
  if (status === 401) return 'Your session has expired. Please sign in again.';
  if (status === 403) return 'You do not have permission to perform this action.';
  if (status === 404) return 'The requested resource was not found.';
  if (status === 413) return 'The uploaded file is too large.';
  if (status === 422) return 'Some of the submitted information is invalid.';
  if (status >= 500) return 'The server ran into a problem. Please try again in a moment.';
  return `Request failed (${status})`;
}

async function request(path, options = {}) {
  const { timeout = DEFAULT_TIMEOUT_MS, skipAuthRedirect = false, ...fetchOptions } = options;

  if (!API_BASE_URL) {
    throw new ApiError('The application is not configured with a backend URL. Set VITE_API_BASE_URL and redeploy.');
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);
  const authHeaders = getAuthHeaders();

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...fetchOptions,
      signal: controller.signal,
      headers: {
        Accept: 'application/json',
        ...(fetchOptions.body instanceof FormData ? {} : fetchOptions.body ? { 'Content-Type': 'application/json' } : {}),
        ...authHeaders,
        ...fetchOptions.headers,
      },
    });
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new ApiError('The server took too long to respond. It may be starting up. Please try again in a moment.');
    }
    throw new ApiError('Unable to reach the server. Check your internet connection and try again. If the problem continues, the server may be waking up or unavailable.');
  } finally {
    clearTimeout(timeoutId);
  }

  if (!response.ok) {
    let detail = '';
    try {
      detail = extractDetail(await response.json());
    } catch {
      // Keep the status-based message if the response has no JSON body.
    }

    if (response.status === 401 && authHeaders.Authorization && !skipAuthRedirect) {
      window.dispatchEvent(new CustomEvent(UNAUTHORIZED_EVENT));
    }
    throw new ApiError(friendlyStatusMessage(response.status, detail), response.status);
  }

  if (response.status === 204) return null;
  const text = await response.text();
  return text ? JSON.parse(text) : null;
}

export const getJobs = () => request('/jobs');
export const getCandidates = () => request('/candidates');
export const getHealth = () => request('/health');
export const getDatabaseHealth = () => request('/db/health');
export const login = (email, password) => request('/auth/login', {
  method: 'POST',
  skipAuthRedirect: true,
  body: JSON.stringify({ email, password }),
});
export const register = (name, email, password) => request('/auth/register', {
  method: 'POST',
  skipAuthRedirect: true,
  body: JSON.stringify({ name, email, password }),
});
export const getCurrentUser = () => request('/auth/me', { skipAuthRedirect: true });
export const createCandidate = (payload) => request('/candidates', {
  method: 'POST',
  body: JSON.stringify(payload),
});
export const updateCandidate = (candidateId, payload) => request(`/candidates/${candidateId}`, {
  method: 'PUT',
  body: JSON.stringify(payload),
});
export const updateCandidateStage = (candidateId, currentStage) => request(`/candidates/${candidateId}/stage`, {
  method: 'PATCH',
  body: JSON.stringify({ current_stage: currentStage }),
});
export const deleteCandidate = (candidateId) => request(`/candidates/${candidateId}`, {
  method: 'DELETE',
});
export const previewCandidateCsv = (file, jobId) => {
  const formData = new FormData();
  formData.append('job_id', String(jobId));
  formData.append('file', file);
  return request('/candidates/upload-csv', {
    method: 'POST',
    timeout: AI_TIMEOUT_MS,
    body: formData,
  });
};
export const importCandidateCsv = (jobId, candidates) => request('/candidates/import-csv', {
  method: 'POST',
  body: JSON.stringify({ job_id: jobId, candidates }),
});
export const uploadDocument = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return request('/documents/upload', { method: 'POST', body: formData, timeout: AI_TIMEOUT_MS });
};
export const listDocuments = () => request('/documents');
export const searchDocuments = (query) => request(`/documents/search?q=${encodeURIComponent(query)}`);
export const confirmAction = (actionId) => request(`/actions/${actionId}/confirm`, { method: 'POST' });
export const rejectAction = (actionId) => request(`/actions/${actionId}/reject`, { method: 'POST' });
export const sendChatMessage = (message, history) => request('/chat', {
  method: 'POST',
  timeout: AI_TIMEOUT_MS,
  body: JSON.stringify({ message, history }),
});
