const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8765';

function getAuthHeaders() {
  const token = sessionStorage.getItem('hireflow_access_token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(path, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 10000);

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        ...(options.body instanceof FormData ? {} : options.body ? { 'Content-Type': 'application/json' } : {}),
        ...getAuthHeaders(),
        ...options.headers,
      },
    });
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new Error('The backend did not respond in time. Check that FastAPI is running and retry.');
    }
    throw new Error('Unable to connect to the backend. Check that FastAPI is running and retry.');
  } finally {
    clearTimeout(timeoutId);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (body.detail) {
        message = Array.isArray(body.detail)
          ? body.detail.map((item) => item.msg).join(', ')
          : body.detail;
      }
    } catch {
      // Keep the HTTP status message if the response has no JSON body.
    }
    throw new Error(message);
  }

  if (response.status === 204) return null;
  return response.json();
}

export const getJobs = () => request('/jobs');
export const getCandidates = () => request('/candidates');
export const getHealth = () => request('/health');
export const login = (email, password) => request('/auth/login', {
  method: 'POST',
  body: JSON.stringify({ email, password }),
});
export const register = (name, email, password) => request('/auth/register', {
  method: 'POST',
  body: JSON.stringify({ name, email, password }),
});
export const getCurrentUser = () => request('/auth/me');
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
  return request('/documents/upload', { method: 'POST', body: formData });
};
export const listDocuments = () => request('/documents');
export const searchDocuments = (query) => request(`/documents/search?q=${encodeURIComponent(query)}`);
export const confirmAction = (actionId) => request(`/actions/${actionId}/confirm`, { method: 'POST' });
export const rejectAction = (actionId) => request(`/actions/${actionId}/reject`, { method: 'POST' });
export const sendChatMessage = (message, history) => request('/chat', {
  method: 'POST',
  body: JSON.stringify({ message, history }),
});
