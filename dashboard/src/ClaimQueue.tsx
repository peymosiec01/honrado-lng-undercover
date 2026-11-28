import { money } from "./format";
import { outcomeLabel, stageLabel, stageTone } from "./labels";
import type { QueueClaim } from "./types";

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
              <span
                className={`status status-${stageTone(claim.status, claim.decision)}`}
              >
                {stageLabel(claim.status, claim.decision)}
              </span>
            </span>
            <span>{claim.summary}</span>
            <span className="claim-class">{claim.coverage_class}</span>
            <span className="claim-outcome">
              Assessment outcome:{" "}
              {claim.decision ? outcomeLabel(claim.decision) : "Not recorded"}
            </span>
            <span className="money">{money(claim.amount_claimed)}</span>
          </button>
        </li>
      ))}
    </ol>
  );
}
