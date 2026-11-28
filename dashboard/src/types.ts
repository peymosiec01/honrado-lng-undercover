export type ClaimStatus =
  "waiting" | "in_progress" | "waiting_for_sign_off" | "decided";

export type DecisionOutcome = "approve" | "decline" | "refer";

export interface QueueClaim {
  claim_id: string;
  queue_position: number;
  summary: string;
  coverage_class: string;
  amount_claimed: number;
  currency: string;
  status: ClaimStatus;
  decision: DecisionOutcome | null;
}

interface NamedRecord {
  name: string;
}

interface Policy {
  policy_number: string;
  effective_from: string;
  effective_to: string;
  limit: number;
  deductible: number;
  sublimit: number;
  waiting_period_hours: number;
  endorsements: { endorsement_id: string; title: string; text: string }[];
}

interface Incident {
  occurred_at: string;
  location: string;
  summary: string;
  details: string;
  initial_cause: string;
}

interface SupportingDocument {
  document_id: string;
  name: string;
  document_type: string;
  content: string;
}

export interface Decision {
  decision: DecisionOutcome;
  recommended_settlement: number;
  explanation: string;
  policy_citations: string[];
  evidence: string[];
  referral_requirements: string[];
}

export interface Calculation {
  eligible_loss: string;
  waiting_period_adjustment: string;
  deductible: string;
  sublimit: string;
  available_limit: string;
  recommended_settlement: string;
  formula: string;
}

export interface ClaimDetail {
  claim_id: string;
  summary: string;
  submitted_on: string;
  amount_claimed: number;
  currency: string;
  status: ClaimStatus;
  sign_off_threshold: number;
  coverage_class: NamedRecord;
  entity: NamedRecord & { entity_type: string; location: string };
  asset: NamedRecord & {
    asset_type: string;
    location: string;
    insured_value: number;
  };
  policy: Policy;
  incident: Incident;
  supporting_documents: SupportingDocument[];
  decision: Decision | null;
  calculation: Calculation | null;
  sign_off: { handler_name: string; note: string } | null;
  payment: { amount: string; currency: string; kind: "simulated" } | null;
}

export interface AuditEvent {
  event_id: number;
  event_type: string;
  message: string;
  details: Record<string, string>;
  created_at: string;
}
