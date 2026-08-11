export const backendUrl = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

export async function backendFetch(path: string, init?: RequestInit) {
  return fetch(`${backendUrl}${path}`, {
    ...init,
    cache: "no-store",
    signal: init?.signal ?? AbortSignal.timeout(60_000),
  });
}