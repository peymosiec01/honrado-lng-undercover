# The oil and gas insurance claims pilot

From the head of Risk and Insurance Operations at H-LNG (Honrado LNG Limited).

## How claims work today

For this fictional pilot, H-LNG manages insurance claims across three coverage classes: Property Damage and Machinery Breakdown, Business Interruption, and Third-Party and Environmental Liability.

Our three claims handlers work through a queue of claims by hand. Claims may relate to LNG processing facilities, pipelines, storage tanks, marine loading infrastructure, machinery, operational disruptions, or third-party incidents.

For each claim, a handler reads the incident report and supporting documents, checks the insured asset or entity, and assesses the loss against the applicable policy schedule and policy wording. The handler considers coverage, exclusions, deductibles, limits, sublimits, waiting periods and previous payments where applicable.

The handler then approves the claim with a recommended settlement amount, declines it or refers it. A claim is referred when it needs specialist judgement, additional evidence, technical investigation or clarification of coverage.

## The pilot

We want an AI agent, the H-LNG Insurance Claims Agent, to work the queue the way a handler does. For each claim it should:

- Read the claim, incident report, supporting documents, insured asset or entity, applicable policy, claim history and policy wording.
- Check whether the incident occurred within the insured period and falls within the applicable coverage.
- Identify applicable exclusions, deductibles, limits, sublimits and waiting periods.
- Approve, decline or refer the claim.
- Calculate the recommended settlement amount when it approves, showing the calculation and applicable policy provisions.
- Explain the decision in two or three sentences, citing the relevant policy sections.
- Refer claims when material evidence is missing, policy wording is ambiguous, or specialist assessment is required.

Our goal is to handle eligible routine claims straight through, as accurately as our handlers do, while retaining human oversight for material or complex losses.

## What the team needs to see

- The queue, with where each claim stands: waiting, in progress, waiting for sign-off or decided.
- Each claim in full, including incident details, insured assets, coverage class, supporting evidence, the agent's decision and its reasons.
- The claimed amount, applicable deductible, coverage limit and recommended settlement, with a calculation breakdown.
- What the agent is doing on a claim while it works, step by step, through observable processing events, evidence checks and tool actions rather than private model reasoning.
- The agent's instructions, read only.

## Rules

- A recommended settlement over $100,000 needs a handler's sign-off. The agent can approve such a claim, but simulated payment waits until a handler signs off. The system must block payment until then, even if the agent tries to pay. This threshold is a configurable pilot assumption, not an H-LNG policy.
- Decisions follow the applicable policy wording and policy schedule, including endorsements and their stated precedence.
- The agent must not invent coverage, evidence, exclusions, financial amounts or policy references.
- Settlement calculations must apply the relevant policy terms, including deductibles, limits, sublimits, waiting periods and previous payments where applicable. Use deterministic calculation tools for financial arithmetic.
- Claims involving unresolved liability, suspected fraud, uncertain loss valuations, conflicting evidence or complex environmental or safety incidents must be referred under the pilot's escalation rules.
- A referral is not a rejection and must explain what evidence or specialist review is required.
- Record the decision, supporting evidence, policy references, calculation, processing events and any human sign-off in an audit trail.
- Our handlers' own decisions on these claims are in `data/evals/`. We use them to check the agent's work. The agent must never see them. Keep evaluation records outside the agent's runtime tools, retrieval indexes and accessible data paths.
- Amounts are in US dollars (USD). No currency conversion is required for the pilot.
- All records, insurance contracts, incidents and settlement amounts are synthetic. The pilot does not represent actual H-LNG insurance arrangements or delegated settlement authority.

## Our records

Everything is in `data/`, described in `data/README.md`: the claims queue, the policies, the insured entities, the insured assets, the coverage classes, the handlers, the incident reports, the supporting documents, the policy wording and the claims manual.

Supporting documents may include engineering inspection reports, equipment repair estimates, maintenance records, production loss reports, financial loss assessments, third-party liability notices and environmental incident reports.

The held-out claims and reference decisions in `data/evals/` are for checking the agent later and stay out of the queue and the agent's accessible data.

## Not for now

- The claims manual. For the pilot, the agent works from the policy wording, policy schedule, endorsements and explicit pilot rules alone.
- No sign-in. Everyone who uses the screens sees everything. This is acceptable only for the isolated synthetic-data demonstration, not production.
- No real payments or financial transactions.
- No messages to insured entities, insurers, brokers, contractors or third parties.
- No integration with live operational technology, production systems or insurer platforms.
- No automated legal, engineering, environmental or safety determinations beyond the supplied evidence and policy terms.
- No policy underwriting, premium calculation, reinsurance administration or regulatory reporting.
