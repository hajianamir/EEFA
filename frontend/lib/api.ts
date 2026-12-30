import { useStore, type AuthUser } from "./store";

/** API client (Phase B/C): attaches the JWT Bearer token, parses the unified
    error envelope ({error:{code,message,field_errors,request_id}}), and
    routes expired sessions back to /login. Calculation endpoints keep the
    legacy {payload} request shape and signatures used across module pages. */

export class ApiError extends Error {
  status: number;
  fieldErrors: { loc: string; msg: string; type?: string }[];
  requestId?: string;
  constructor(message: string, status: number, fieldErrors: ApiError["fieldErrors"] = [], requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
    this.requestId = requestId;
  }
}

function authHeaders(): Record<string, string> {
  const token = useStore.getState().token;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

function handleUnauthorized() {
  useStore.getState().clearAuth();
  if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- 401 handler lives outside React; full navigation resets in-memory state on auth expiry
    window.location.assign("/login");
  }
}

async function toApiError(r: Response): Promise<ApiError> {
  const j: any = await r.json().catch(() => ({}));
  const err = j?.error;
  if (err && typeof err.message === "string") {
    const fields: ApiError["fieldErrors"] = Array.isArray(err.field_errors) ? err.field_errors : [];
    const suffix = fields.length ? ` (${fields.map((f) => `${f.loc}: ${f.msg}`).join("; ")})` : "";
    return new ApiError(`${err.message}${suffix}`, r.status, fields, err.request_id);
  }
  const d = j?.detail;
  return new ApiError(typeof d === "string" ? d : `Request failed (${r.status})`, r.status);
}

export async function apiFetch(url: string, init: RequestInit = {}): Promise<Response> {
  const headers: Record<string, string> = {
    ...(init.headers as Record<string, string> | undefined),
    ...authHeaders(),
  };
  const r = await fetch(url, { ...init, headers });
  if (r.status === 401) handleUnauthorized();
  return r;
}

export async function postJSON(url: string, payload: any) {
  const r = await apiFetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ payload }),
  });
  if (!r.ok) throw await toApiError(r);
  return r.json().catch(() => ({}));
}

export async function getJSON(url: string) {
  const r = await apiFetch(url);
  if (!r.ok) throw await toApiError(r);
  return r.json().catch(() => ({}));
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export async function login(username: string, password: string): Promise<LoginResponse> {
  const r = await fetch("/api/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!r.ok) throw await toApiError(r);
  return r.json();
}

export async function fetchMe(): Promise<AuthUser> {
  const r = await apiFetch("/api/v1/me");
  if (!r.ok) throw await toApiError(r);
  return r.json();
}
