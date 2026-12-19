import { notify } from "@/lib/notifications";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  readonly status: number;
  readonly details: unknown;

  constructor(status: number, message: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

function readCookie(name: string) {
  if (typeof document === "undefined") return null;
  const row = document.cookie.split("; ").find((value) => value.startsWith(`${name}=`));
  return row ? decodeURIComponent(row.slice(name.length + 1)) : null;
}

async function parseError(response: Response) {
  const body = await response.json().catch(() => ({}));
  let message = response.statusText || "Request failed";
  if (typeof body?.detail === "string") message = body.detail;
  else if (Array.isArray(body?.detail))
    message = body.detail
      .map((item: { field?: string; message?: string; msg?: string }) =>
        [
          item.field?.replace(/^body\./, "").replace(/_/g, " "),
          item.message ?? item.msg ?? "Invalid request",
        ]
          .filter(Boolean)
          .join(" - "),
      )
      .join(" · ");
  if (response.status === 429) {
    const wait = Number(response.headers.get("Retry-After"));
    message =
      wait > 0
        ? "Too many requests. Try again in " + wait + " seconds."
        : "Too many requests. Please try again shortly.";
  }
  if (response.status >= 500)
    message = "The server could not complete your request. Please try again in a moment.";
  return new ApiError(response.status, message, body?.detail);
}

let refreshing: Promise<unknown> | null = null;
let sessionVersion = 0;

function renewSession() {
  if (!refreshing) {
    refreshing = sendRequest("/api/v1/auth/refresh", { method: "POST" }, false)
      .then(() => {
        sessionVersion++;
      })
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  try {
    return await sendRequest<T>(path, options);
  } catch (error) {
    if (error instanceof ApiError && !(path === "/api/v1/auth/me" && error.status === 401)) {
      notify(error.message);
    }
    throw error;
  }
}

async function sendRequest<T>(path: string, options: RequestInit, retry = true): Promise<T> {
  const version = sessionVersion;
  const headers = new Headers(options.headers);
  const method = (options.method ?? "GET").toUpperCase();
  const isFormData = options.body instanceof FormData;

  if (!isFormData && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");

  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = readCookie("hirelens_csrf");
    if (csrf) headers.set("X-CSRF-Token", csrf);
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
    credentials: "include",
  }).catch(() => {
    throw new ApiError(0, "Could not reach HireLens. Check your connection and try again.");
  });

  const canRenew = !/^\/api\/v1\/auth\/(login|register|refresh|csrf)$/.test(path);
  if (response.status === 401 && retry && canRenew && readCookie("hirelens_csrf")) {
    try {
      if (version === sessionVersion) await renewSession();
      return sendRequest<T>(path, options, false);
    } catch (error) {
      if (error instanceof ApiError && [401, 403].includes(error.status)) {
        window.dispatchEvent(new Event("hirelens:expired"));
        throw new ApiError(401, "Your session has expired. Please sign in again.");
      }
      throw error;
    }
  }

  if (response.status === 401 && canRenew) window.dispatchEvent(new Event("hirelens:expired"));
  if (!response.ok) throw await parseError(response);
  if (response.status === 204) return undefined as T;
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(
      response.status,
      "HireLens returned an unreadable response. Refresh the page and try again.",
    );
  }
}

export function apiBaseUrl() {
  return API_URL;
}
