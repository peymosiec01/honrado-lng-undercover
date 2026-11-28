import { money } from "./format";
import type { QueueClaim } from "./types";

const statusLabel: Record<QueueClaim["status"], string> = {
  waiting: "Waiting",
  in_progress: "In progress",
  waiting_for_sign_off: "Waiting for sign-off",
  decided: "Decided",
};

interface Props {
  claims: QueueClaim[];
  selectedId: string | null;
  onSelect: (claimId: string) => void;
}

export function ClaimQueue({ claims, selectedId, onSelect }: Readonly<Props>) {
  if (claims.length === 0) {
    return <p className="empty-state">There are no claims in the queue.</p>;
  }
  return (
    <ol className="claim-list" aria-label="Claims queue">
      {claims.map((claim) => (
        <li key={claim.claim_id}>
          <button
            className={
              claim.claim_id === selectedId
                ? "claim-card selected"
                : "claim-card"
            }
            onClick={() => {
              onSelect(claim.claim_id);
            }}
            type="button"
          >
            <span className="claim-card-heading">
              <strong>{claim.claim_id}</strong>
              <span className={`status status-${claim.status}`}>
                {statusLabel[claim.status]}
              </span>
            </span>
            <span>{claim.summary}</span>
            <span className="claim-class">{claim.coverage_class}</span>
            <span className="money">{money(claim.amount_claimed)}</span>
          </button>
        </li>
      ))}
    </ol>
  );
}
