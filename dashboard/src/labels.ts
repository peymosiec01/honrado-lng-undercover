import type { ClaimStatus, DecisionOutcome } from "./types";

export function outcomeLabel(outcome: DecisionOutcome): string {
  const labels: Record<DecisionOutcome, string> = {
    approve: "Approval recommended",
    decline: "Declined",
    refer: "Referred",
  };
  return labels[outcome];
}

export function stageLabel(
  status: ClaimStatus,
  outcome: DecisionOutcome | null,
): string {
  if (status === "waiting") return "Awaiting assessment";
  if (status === "in_progress") return "Assessment in progress";
  if (status === "waiting_for_sign_off") return "Handler sign-off required";
  if (outcome === "refer") return "Referred for review";
  if (outcome === "decline") return "Closed - declined";
  if (outcome === "approve") return "Approved";
  return "Assessment complete";
}

export function stageTone(
  status: ClaimStatus,
  outcome: DecisionOutcome | null,
): string {
  if (status === "waiting_for_sign_off" || outcome === "refer")
    return "warning";
  if (outcome === "decline") return "declined";
  if (outcome === "approve") return "approved";
  return status;
}
