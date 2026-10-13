import { createApiClient } from "./api-client.mjs";

// Keep the port in sync with the backend start command.
export const API_BASE = "http://127.0.0.1:8000";
export const apiClient = createApiClient(API_BASE);
export const request = apiClient.request;
