export const API_KEY = process.env.NEXT_PUBLIC_API_KEY || "";

export function buildApiHeaders(options?: { token?: string | null; json?: boolean }): Record<string, string> {
  const headers: Record<string, string> = {};
  if (API_KEY) {
    headers["X-API-Key"] = API_KEY;
  }
  if (options?.token) {
    headers["Authorization"] = `Bearer ${options.token}`;
  }
  if (options?.json) {
    headers["Content-Type"] = "application/json";
  }
  return headers;
}
