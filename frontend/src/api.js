export async function api(path, { method = "GET", data, token, signal } = {}) {
  const headers = {};
  if (data !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = "Bearer " + token;
  const response = await fetch("/api" + path, {
    method,
    headers,
    signal,
    body: data === undefined ? undefined : JSON.stringify(data),
  });
  if (response.status === 204) return null;
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(
      payload.detail || "Could not complete the request. Please try again.",
    );
    error.status = response.status;
    throw error;
  }
  return payload;
}
