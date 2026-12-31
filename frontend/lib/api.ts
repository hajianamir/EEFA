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

/** Narrow an unknown thrown value to a display message (F9: replaces
    `catch (e: any)` + `e.message` access patterns across pages). */
export function errMsg(e: unknown): string {
  return e instanceof Error ? e.message : String(e);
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

interface ApiErrorBody {
  error?: { message?: unknown; field_errors?: unknown; request_id?: unknown };
  detail?: unknown;
}

function isFieldError(x: unknown): x is { loc: string; msg: string; type?: string } {
  return typeof x === "object" && x !== null && "loc" in x && "msg" in x;
}

async function toApiError(r: Response): Promise<ApiError> {
  const j = (await r.json().catch(() => ({}))) as ApiErrorBody;
  const err = j?.error;
  if (err && typeof err.message === "string") {
    const fields: ApiError["fieldErrors"] = Array.isArray(err.field_errors) ? err.field_errors.filter(isFieldError) : [];
    const suffix = fields.length ? ` (${fields.map((f) => `${f.loc}: ${f.msg}`).join("; ")})` : "";
    return new ApiError(`${err.message}${suffix}`, r.status, fields, typeof err.request_id === "string" ? err.request_id : undefined);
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

export async function postJSON<T = unknown>(url: string, payload: unknown): Promise<T> {
  const r = await apiFetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ payload }),
  });
  if (!r.ok) throw await toApiError(r);
  return (await r.json().catch(() => ({}))) as T;
}

export async function getJSON<T = unknown>(url: string): Promise<T> {
  const r = await apiFetch(url);
  if (!r.ok) throw await toApiError(r);
  return (await r.json().catch(() => ({}))) as T;
}

/** POST without the {payload} wrapper (levelized/carriers v1 routers take
    the body directly). Errors throw the same ApiError as postJSON. */
export async function postRaw<T = unknown>(url: string, body: unknown): Promise<T> {
  const r = await apiFetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw await toApiError(r);
  return (await r.json().catch(() => ({}))) as T;
}

export async function getRaw<T = unknown>(url: string): Promise<T> {
  const r = await apiFetch(url);
  if (!r.ok) throw await toApiError(r);
  return (await r.json().catch(() => ({}))) as T;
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
