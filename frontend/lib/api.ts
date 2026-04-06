import type {
  CreateComparisonRequest,
  CreateComparisonResponse,
  StatusResponse,
  ReportResponse,
  AskResponse,
} from "@/types";

const BASE = "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Request failed");
  }
  return res.json();
}

export const api = {
  createComparison: (body: CreateComparisonRequest) =>
    request<CreateComparisonResponse>("/comparisons", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  getStatus: (id: string) =>
    request<StatusResponse>(`/comparisons/${id}/status`),

  getReport: (id: string) =>
    request<ReportResponse>(`/comparisons/${id}/report`),

  deleteComparison: (id: string) =>
    fetch(`${BASE}/comparisons/${id}`, { method: "DELETE" }),

  ask: (id: string, question: string) =>
    request<AskResponse>(`/comparisons/${id}/ask`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
};
