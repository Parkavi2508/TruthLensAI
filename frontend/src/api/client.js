/**
 * TruthLens AI Backend API Client
 *
 * Connected strictly to the existing Flask endpoints in app.py.
 * Supports VITE_API_BASE_URL for deployed environments (e.g., Vercel frontend
 * calling a remote backend), while defaulting to an empty string in local
 * development so Vite's /api proxy handles requests transparently.
 * Never returns mock data.
 */

const RAW_API_BASE = import.meta.env.VITE_API_BASE_URL;
const API_BASE_URL =
  typeof RAW_API_BASE === "string" ? RAW_API_BASE.trim().replace(/\/+$/, "") : "";

/**
 * Resolve an API path against the configured base URL without duplicate slashes.
 * If VITE_API_BASE_URL is unset or empty, returns the original relative path (e.g. "/api/health")
 * for Vite local development proxying.
 */
export function resolveApiUrl(path) {
  const cleanPath = path.startsWith("/") ? path : `/${path}`;
  return API_BASE_URL ? `${API_BASE_URL}${cleanPath}` : cleanPath;
}

export class ApiError extends Error {
  constructor(message, { status = 0, errorCode = "API_ERROR", payload = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
    this.payload = payload;
  }
}

async function requestJson(path, options = {}) {
  const url = resolveApiUrl(path);
  const response = await fetch(url, {
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.headers || {}),
    },
    ...options,
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok || (data && data.ok === false)) {
    const message =
      (data && data.error) || `Request failed with status ${response.status}`;
    const errorCode = (data && data.error_code) || `HTTP_${response.status}`;
    throw new ApiError(message, {
      status: response.status,
      errorCode,
      payload: data,
    });
  }

  return data;
}

function buildQuery(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim() !== "") {
      qs.set(key, String(value));
    }
  });
  const encoded = qs.toString();
  return encoded ? `?${encoded}` : "";
}

/** GET /api/health */
export function getHealth() {
  return requestJson("/api/health");
}

/** POST /api/verify */
export function verifyClaim(claim, topK, requestId) {
  const body = { claim };
  if (topK !== undefined && topK !== null) {
    body.top_k = topK;
  }
  if (requestId) {
    body.request_id = requestId;
  }
  return requestJson("/api/verify", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

/** GET /api/claims/examples */
export function getExampleClaims() {
  return requestJson("/api/claims/examples");
}

/** GET /api/dashboard */
export function getDashboard() {
  return requestJson("/api/dashboard");
}

/** GET /api/evidence */
export function getEvidence(params = {}) {
  return requestJson(`/api/evidence${buildQuery(params)}`);
}

/** GET /api/reports */
export function getReports() {
  return requestJson("/api/reports");
}

/** Build URL for GET /api/reports/<filename>/pdf with optional page anchor */
export function getReportPdfUrl(filename, pageNumber) {
  const base = resolveApiUrl(`/api/reports/${encodeURIComponent(filename)}/pdf`);
  return pageNumber ? `${base}#page=${pageNumber}` : base;
}

/** GET /api/history */
export function getHistory(params = {}) {
  return requestJson(`/api/history${buildQuery(params)}`);
}

/** GET /api/history/<verification_id> */
export function getHistoryDetail(verificationId) {
  return requestJson(`/api/history/${encodeURIComponent(verificationId)}`);
}
