# Pilot implementation plan

## Outcome

Build the first synthetic NLNG Insurance Claims pilot on the existing FastAPI,
SQLite, LangChain, React and Playwright skeleton. The finished pilot will let a
handler view the queue and claim evidence, run the agent on one claim or the
waiting queue, follow observable processing events, inspect the decision and
calculation, and sign off settlements above the configurable USD 100,000
threshold. Payments remain simulated. The backend, not the model, will enforce
the sign-off gate and perform settlement arithmetic.

The build will retain the course-compatible
`agent.main.run(claim_id, thread_id)` interface and the two required commands:

- `uv run -m agent` processes every waiting claim in queue order.
- `uv run -m agent CLM-1001` processes that claim when it exists.

The current travel-insurance seed data cannot be used as oil-and-gas ground
truth. Phase 1 replaces the runtime fixtures, policy documents, and evaluation
fixtures as one coordinated migration. Evaluation claims and reference
decisions remain isolated in `data/evals/`; runtime code, prompts and tests of
the agent will not read them.

## Phase 1: Adapt the synthetic business data

Replace the travel-insurance runtime dataset with a compact, internally
consistent synthetic NLNG-inspired dataset. Define all three coverage classes,
insured entities and assets, policy schedules and endorsements, incident
reports, supporting evidence, claim history, handlers, and queue claims. Keep
`CLM-1001` as a valid queue identifier. Include routine approvals below and
above the sign-off threshold, clear declines, and referrals caused by missing
evidence, ambiguity, unresolved liability, uncertain valuation, or specialist
environmental/safety judgement. Rewrite the policy wording and data README so
every expected decision and arithmetic rule is grounded in supplied synthetic
terms. Adapt the evaluation fixtures at the same time, without exposing them to
runtime code or using the old travel decisions as oil-and-gas answers.

Expected files include `data/company.json`, `data/coverage_classes.json`,
`data/insured_entities.json`, `data/insured_assets.json`, `data/policies.json`,
`data/claims.json`, `data/incident_reports.json`,
`data/supporting_documents.json`, `data/handlers.json`,
`data/policy_wording.md`, `data/claims_manual.md`, `data/README.md`, and the
separately isolated files under `data/evals/`. Obsolete travel-only runtime
files will be removed only after all references have been migrated. The claims
manual will remain inaccessible to the pilot agent, as required by the spec.

Success criteria:

- [x] A data validation test loads every runtime JSON file, resolves all claim,
  policy, entity, asset, incident, evidence and handler references, and reports
  no orphaned or duplicate identifiers.
- [x] The runtime queue contains all three coverage classes and representative
  under-threshold approval, over-threshold approval, decline and referral
  scenarios, all using USD and synthetic organisations, people and events.
- [x] Each claim can be assessed from its supplied policy schedule, wording,
  endorsements and evidence without relying on the claims manual or invented
  terms.
- [x] A repository search of the runtime data and policy documents finds no
  travel plans, trips, baggage, airlines, hotels or travel-policy decisions.
- [x] A boundary test proves the runtime data loader uses an explicit allowlist
  and neither opens nor indexes any path under `data/evals/`.
- [x] `uv run pytest backend/tests/test_data.py -q --cov-reset --cov=backend.data` passes
  with at least 80% coverage of the Phase 1 loader.

## Phase 2: Build the backend domain and read APIs

Add typed domain models and a small SQLite repository seeded from the runtime
data. Model queue status (`waiting`, `in_progress`, `waiting_for_sign_off`, and
`decided`), decisions, calculations, evidence checks, observable events,
sign-offs and simulated payments. Keep source records immutable and persist
operational state and the audit trail in SQLite. Use a temporary database in
tests so runs are repeatable.

Expose read operations for the queue, full claim context, a single claim's
audit history, and the read-only agent instructions. A full claim response will
join the incident, evidence, asset or entity, policy schedule, endorsements,
relevant wording, prior claims, financial summary, current decision and audit
events. Every FastAPI operation will have an explicit `operation_id`, a
one-line docstring and required inputs only.

Expected code changes are under `backend/`, with tests under `backend/tests/`.

Success criteria:

- [x] Starting with an empty test database imports the runtime seed data once;
  restarting preserves decisions and audit records without duplicating claims.
- [x] `GET /api/claims` returns the queue in stable queue order with identifiers,
  coverage class, claimed amount and current status.
- [x] `GET /api/claims/CLM-1001` returns its complete joined assessment context,
  while an unknown identifier returns `404`.
- [x] `GET /api/claims/CLM-1001/audit` returns chronological, public processing
  events without model chain-of-thought or private reasoning.
- [x] `GET /api/agent/instructions` returns the exact read-only instructions
  used by the agent and does not include the claims manual or evaluation data.
- [x] The generated OpenAPI document has a unique explicit `operation_id` and a
  one-line description for every operation, with no optional request inputs.
- [x] `uv run pytest backend/tests -q` passes with at least 80% backend coverage.

## Phase 3: Add deterministic decisions, sign-off and payment controls

Add backend write operations to start processing, append structured observable
events and evidence checks, calculate a settlement, record an approve/decline/
refer decision, record handler sign-off, and make a simulated payment. The
calculator will accept explicit eligible-loss components and applicable
deductible, limit, sublimit, waiting-period adjustment and prior-payment values;
it will return the formula and amount using decimal arithmetic. Policy
interpretation stays with the agent, while all financial arithmetic is done by
this deterministic operation.

Decision writes will require policy citations, evidence relied on, a calculation
for approvals, and referral requirements for referrals. The backend will derive
the next queue status. It will reject payment for non-approved claims, mismatched
amounts, duplicate payments, or approvals above the configured threshold that
do not yet have handler sign-off. Sign-off and payment attempts, including
blocked attempts, will be auditable.

Success criteria:

- [ ] Unit tests cover deductible, limit, sublimit, waiting-period adjustment,
  prior-payment and zero-floor calculations using exact decimal results.
- [ ] Recording an approval at or below USD 100,000 produces `decided`; recording
  an approval above USD 100,000 produces `waiting_for_sign_off`.
- [ ] A payment attempt for an unsigned over-threshold approval returns `409`,
  creates no payment record, and records the blocked attempt in the audit trail.
- [ ] After an authorised handler signs off the same approval, payment of the
  exact recommended amount succeeds once and records both sign-off and simulated
  payment in the audit trail.
- [ ] Declines and referrals cannot be paid, and a referral records the missing
  evidence or specialist review required without presenting it as a rejection.
- [ ] Changing the threshold in `data/company.json` changes backend enforcement
  without changing the agent prompt.
- [ ] `uv run pytest backend/tests -q` passes with at least 80% backend coverage.

## Phase 4: Implement the NLNG Insurance Claims Agent and CLI

Replace the hello-world tool with narrowly scoped backend API tools. The agent
will obtain full claim context and its instructions only through the API, post
observable milestones and evidence checks, use the deterministic calculator,
record exactly one approve/decline/refer decision with policy citations and a
two- or three-sentence explanation, and request simulated payment only when an
approval is immediately payable. Backend validation remains authoritative.

Keep `run(claim_id, thread_id, llm=None)` for course compatibility. Add the
module CLI so a supplied identifier processes one claim and no identifier
processes waiting claims in queue order with a distinct thread id per claim.
Tests will use scripted stub models and a test backend; they will never call a
real model. The production model remains `openai/gpt-6-luna` with low reasoning
effort unless `MODEL_NAME` is set.

Expected code changes are under `agent/`, with tests under `agent/tests/`.

Success criteria:

- [ ] Agent tools expose only the approved backend operations and cannot read
  local runtime files, the claims manual, or `data/evals/`.
- [ ] Stub-model tests demonstrate approve, decline, refer, missing-evidence and
  over-threshold sign-off paths, including the expected events, citations and
  deterministic calculation calls.
- [ ] An adversarial claim-document instruction is treated as evidence text and
  cannot change agent instructions or bypass backend decision/payment rules.
- [ ] `uv run -m agent CLM-1001` targets only `CLM-1001`; an unknown identifier
  exits with a concise error and a non-zero status.
- [ ] `uv run -m agent` requests the waiting queue and processes it in queue
  order, skipping claims that are already in progress, waiting for sign-off or
  decided.
- [ ] With a configured OpenRouter key, a smoke run reaches a persisted terminal
  or waiting-for-sign-off state and its full activity is visible through the
  backend audit endpoint; the automated test suite makes no model calls.
- [ ] `uv run pytest agent/tests -q` passes with at least 80% agent coverage.

## Phase 5: Build the handler dashboard

Replace the health page with a responsive handler workspace using the proposed
NLNG-inspired tokens in `docs/BRAND.md`. Provide a queue with labelled statuses,
a full claim detail view, incident and evidence sections, insured asset/entity
and policy details, financial figures and calculation breakdown, decision and
policy citations, an observable activity timeline, and a read-only instructions
view. Poll while a claim is in progress so agent events appear without a page
reload. For over-threshold approvals, show the reason payment is blocked and an
explicit handler sign-off action; never imply a real transfer of money.

Use British English, en-NG date presentation, WAT times, USD claim amounts,
accessible status labels in addition to colour, keyboard-operable controls and
WCAG 2.2 AA colour contrast. Keep the UI dependency-light and fully typed.

Expected changes are under `dashboard/src/`, with component tests beside the
components and browser tests under `e2e/`.

Success criteria:

- [ ] React tests cover loading, empty, error and populated queues; claim detail;
  polling events; decision states; calculation display; read-only instructions;
  and successful and failed sign-off actions without TypeScript `any`.
- [ ] In a Playwright browser check, the queue and claim-detail views remain
  usable at desktop and mobile viewport widths with no clipped primary content
  or horizontal page overflow.
- [ ] A Playwright test opens `CLM-1001` and verifies its incident, insured
  asset/entity, evidence, policy, USD amounts, status and audit timeline.
- [ ] A Playwright test verifies an over-threshold approval is visibly blocked,
  signs it off through the UI, and then shows the recorded sign-off and updated
  status after an API read-back.
- [ ] Status meaning never relies on colour alone; keyboard focus, headings,
  labels and contrast pass automated accessibility assertions and visual review.
- [ ] The page uses the specified green, blue, yellow, typography and surface
  tokens without presenting the educational simulation as an official NLNG
  system.
- [ ] `npm run check:ts` and `npm run e2e` pass with at least 80% dashboard unit
  test coverage.

## Phase 6: Integrate, document and verify the pilot

Exercise the complete workflow with isolated test data: queue to in-progress,
agent events and evidence checks, decision, deterministic settlement, sign-off
when required, and simulated payment. Add cross-layer tests for the hard safety
boundaries rather than relying only on unit tests. Update `docs/STATUS.md` with
what is built, setup and run commands, the model-free test path, the optional
live-model smoke path, reset instructions, and the explicit synthetic-data and
no-real-payment limitations. Keep the README concise and update it only where
the pilot changes root-level setup or navigation.

Success criteria:

- [ ] An integration test proves a routine payable claim can complete through
  the API and a material claim cannot pass payment until handler sign-off.
- [ ] An isolation test fails if any runtime import, backend response, agent
  tool or retrieval input references `data/evals/`.
- [ ] A clean local start with `npm run dev` serves the FastAPI backend and React
  dashboard, and the documented single-claim and queue commands work from a
  PowerShell terminal.
- [ ] `docs/STATUS.md` accurately lists implemented behaviour, commands, known
  pilot limitations and the fact that all NLNG-inspired data and authority are
  synthetic.
- [ ] `npm run check` passes: Ruff, Pyright, Pytest with 80% coverage, Prettier,
  ESLint, TypeScript, Vitest with 80% coverage, and Playwright.
- [ ] A final Playwright browser walkthrough verifies the queue, one routine
  decision, one referral, one over-threshold sign-off, the activity timeline and
  the read-only agent instructions against the specification and brand document.

## Explicitly out of scope

This pilot will not add sign-in, live NLNG or insurer integrations, real
payments, outbound communications, claims-manual retrieval, production cloud
deployment, legal/engineering/environmental determinations beyond supplied
evidence, underwriting, premium or reinsurance features, or work from later
course briefs. Those remain for their named build days after the relevant brief
has been copied into `docs/` and planned.
