import { localDate, localDateTime, money } from "./format";
import type { AuditEvent, ClaimDetail as ClaimDetailType } from "./types";

interface Props {
  claim: ClaimDetailType;
  audit: AuditEvent[];
  signingOff: boolean;
  signOffError: string | null;
  onSignOff: () => void;
}

function FinancialSummary({ claim }: Readonly<{ claim: ClaimDetailType }>) {
  return (
    <section className="panel" aria-labelledby="financial-heading">
      <h3 id="financial-heading">Financial summary</h3>
      <dl className="metrics">
        <div>
          <dt>Claimed</dt>
          <dd>{money(claim.amount_claimed)}</dd>
        </div>
        <div>
          <dt>Deductible</dt>
          <dd>{money(claim.policy.deductible)}</dd>
        </div>
        <div>
          <dt>Policy limit</dt>
          <dd>{money(claim.policy.limit)}</dd>
        </div>
        <div>
          <dt>Recommended</dt>
          <dd>{money(claim.decision?.recommended_settlement ?? 0)}</dd>
        </div>
      </dl>
      {claim.calculation ? (
        <div className="calculation" data-testid="calculation">
          <strong>Calculation</strong>
          <p>
            {money(claim.calculation.eligible_loss)} eligible loss −{" "}
            {money(claim.calculation.waiting_period_adjustment)} waiting-period
            adjustment − {money(claim.calculation.deductible)} deductible
          </p>
          <p>Result: {money(claim.calculation.recommended_settlement)}</p>
        </div>
      ) : (
        <p>No settlement calculation has been recorded.</p>
      )}
    </section>
  );
}

function Decision({ claim }: Readonly<{ claim: ClaimDetailType }>) {
  if (!claim.decision)
    return (
      <p className="empty-state">The agent has not recorded a decision.</p>
    );
  return (
    <section className="panel" aria-labelledby="decision-heading">
      <div className="section-heading">
        <h3 id="decision-heading">Decision</h3>
        <span className={`decision decision-${claim.decision.decision}`}>
          {claim.decision.decision}
        </span>
      </div>
      <p>{claim.decision.explanation}</p>
      <p>
        <strong>Policy citations:</strong>{" "}
        {claim.decision.policy_citations.join(", ")}
      </p>
      {claim.decision.referral_requirements.length > 0 ? (
        <p>
          <strong>Required review:</strong>{" "}
          {claim.decision.referral_requirements.join(", ")}
        </p>
      ) : null}
      {claim.payment ? (
        <p className="success-message">
          Simulated payment recorded: {money(claim.payment.amount)}
        </p>
      ) : null}
    </section>
  );
}

function SignOff({
  claim,
  signingOff,
  signOffError,
  onSignOff,
}: Readonly<Props>) {
  if (claim.status !== "waiting_for_sign_off") {
    return claim.sign_off ? (
      <p className="success-message">
        Signed off by {claim.sign_off.handler_name}.
      </p>
    ) : null;
  }
  return (
    <section className="sign-off" aria-labelledby="signoff-heading">
      <h3 id="signoff-heading">Handler sign-off required</h3>
      <p>
        The recommendation is above {money(claim.sign_off_threshold)}. Simulated
        payment is blocked until an authorised handler signs off.
      </p>
      {signOffError ? <p role="alert">{signOffError}</p> : null}
      <button type="button" onClick={onSignOff} disabled={signingOff}>
        {signingOff ? "Signing off…" : "Sign off recommendation"}
      </button>
    </section>
  );
}

export function ClaimDetail(props: Readonly<Props>) {
  const { claim, audit } = props;
  return (
    <article className="claim-detail" aria-labelledby="claim-heading">
      <header className="detail-header">
        <div>
          <p className="eyebrow">Claim {claim.claim_id}</p>
          <h2 id="claim-heading">{claim.summary}</h2>
        </div>
        <span className={`status status-${claim.status}`}>
          {claim.status.replaceAll("_", " ")}
        </span>
      </header>
      <p className="subtle">
        Submitted {localDate(claim.submitted_on)} · {claim.coverage_class.name}
      </p>
      <SignOff {...props} />
      <div className="detail-grid">
        <section className="panel">
          <h3>Incident</h3>
          <p>
            <strong>{claim.incident.summary}</strong>
          </p>
          <p>{claim.incident.details}</p>
          <dl>
            <dt>Occurred</dt>
            <dd>{localDateTime(claim.incident.occurred_at)}</dd>
            <dt>Location</dt>
            <dd>{claim.incident.location}</dd>
            <dt>Initial cause</dt>
            <dd>{claim.incident.initial_cause}</dd>
          </dl>
        </section>
        <section className="panel">
          <h3>Insured interest</h3>
          <dl>
            <dt>Entity</dt>
            <dd>{claim.entity.name}</dd>
            <dt>Asset</dt>
            <dd>{claim.asset.name}</dd>
            <dt>Asset type</dt>
            <dd>{claim.asset.asset_type}</dd>
            <dt>Policy</dt>
            <dd>{claim.policy.policy_number}</dd>
            <dt>Period</dt>
            <dd>
              {localDate(claim.policy.effective_from)} –{" "}
              {localDate(claim.policy.effective_to)}
            </dd>
          </dl>
        </section>
      </div>
      <FinancialSummary claim={claim} />
      <Decision claim={claim} />
      <section className="panel" aria-labelledby="evidence-heading">
        <h3 id="evidence-heading">Supporting evidence</h3>
        <div className="evidence-list">
          {claim.supporting_documents.map((document) => (
            <details key={document.document_id}>
              <summary>{document.name}</summary>
              <p>{document.content}</p>
              <small>
                {document.document_type.replaceAll("_", " ")} ·{" "}
                {document.document_id}
              </small>
            </details>
          ))}
        </div>
      </section>
      <section className="panel" aria-labelledby="activity-heading">
        <h3 id="activity-heading">Processing activity</h3>
        {audit.length === 0 ? (
          <p>No processing events have been recorded.</p>
        ) : (
          <ol className="timeline">
            {audit.map((event) => (
              <li key={event.event_id}>
                <span className="event-dot" aria-hidden="true" />
                <div>
                  <strong>{event.message}</strong>
                  <small>
                    {localDateTime(event.created_at)} UTC+1 ·{" "}
                    {event.event_type.replaceAll("_", " ")}
                  </small>
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>
    </article>
  );
}
