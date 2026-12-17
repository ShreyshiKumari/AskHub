const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");

const TOKEN_KEY = "askhub_token";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message = data?.error || `Request failed (${response.status})`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export const api = {
  register: (payload) =>
    apiRequest("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) =>
    apiRequest("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  logout: () => apiRequest("/auth/logout", { method: "POST" }),
  me: () => apiRequest("/auth/me"),

  listQuestions: ({ q = "", tag = "", sort = "newest", page = 1 } = {}) => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (tag) params.set("tag", tag);
    if (sort) params.set("sort", sort);
    params.set("page", String(page));
    return apiRequest(`/questions?${params.toString()}`);
  },
  getQuestion: (id) => apiRequest(`/questions/${id}`),
  createQuestion: (payload) =>
    apiRequest("/questions", { method: "POST", body: JSON.stringify(payload) }),
  updateQuestion: (id, payload) =>
    apiRequest(`/questions/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteQuestion: (id) => apiRequest(`/questions/${id}`, { method: "DELETE" }),

  listTags: () => apiRequest("/tags"),

  createAnswer: (questionId, body) =>
    apiRequest(`/questions/${questionId}/answers`, {
      method: "POST",
      body: JSON.stringify({ body }),
    }),
  updateAnswer: (answerId, body) =>
    apiRequest(`/answers/${answerId}`, {
      method: "PUT",
      body: JSON.stringify({ body }),
    }),
  deleteAnswer: (answerId) => apiRequest(`/answers/${answerId}`, { method: "DELETE" }),
  acceptAnswer: (answerId) => apiRequest(`/answers/${answerId}/accept`, { method: "POST" }),

  voteQuestion: (questionId, value) =>
    apiRequest(`/questions/${questionId}/vote`, {
      method: "POST",
      body: JSON.stringify({ value }),
    }),
  voteAnswer: (answerId, value) =>
    apiRequest(`/answers/${answerId}/vote`, {
      method: "POST",
      body: JSON.stringify({ value }),
    }),

  findSimilar: (title, signal) => {
    const params = new URLSearchParams({ title, limit: "5" });
    return apiRequest(`/similar?${params.toString()}`, { signal });
  },
  suggestTags: (title, body, signal) =>
    apiRequest("/suggest-tags", {
      method: "POST",
      body: JSON.stringify({ title, body, limit: 5 }),
      signal,
    }),
};
