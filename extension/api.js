// Keep the port in sync with the backend start command.
export const API_BASE = "http://127.0.0.1:8000";

export async function request(path) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5000);
  try {
    const response = await fetch(`${API_BASE}${path}`, { signal: controller.signal });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      const error = new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status}).`);
      error.status = response.status;
      throw error;
    }
    return await response.json();
  } catch (error) {
    if (error.name === "AbortError" || error instanceof TypeError) {
      throw new Error("Cannot reach the API. Start the backend, then try again.");
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}
