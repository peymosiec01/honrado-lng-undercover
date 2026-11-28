import type { AuditEvent, ClaimDetail, QueueClaim } from "./types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok)
    throw new Error(`Request failed with ${String(response.status)}`);
  return (await response.json()) as T;
}

export const api = {
  claims: () => request<QueueClaim[]>("/api/claims"),
  claim: (claimId: string) => request<ClaimDetail>(`/api/claims/${claimId}`),
  audit: (claimId: string) =>
    request<AuditEvent[]>(`/api/claims/${claimId}/audit`),
  instructions: async () => {
    const result = await request<{ instructions: string }>(
      "/api/agent/instructions",
    );
    return result.instructions;
  },
  signOff: (claimId: string) =>
    request<ClaimDetail>(`/api/claims/${claimId}/sign-off`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        handler_id: "HND-01",
        note: "Evidence, calculation and recommendation reviewed in the pilot.",
      }),
    }),
};
