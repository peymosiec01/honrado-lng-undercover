# H-LNG oil and gas insurance claims pilot

[My pilot repository and branch](https://github.com/mosebabalola/undercover/tree/week1day3-mosebabalola)

I adapted UnderCover from Ed Donner's _AI FDE: The Forward Deployed Engineer &
Agentic AI Architect_ course into an oil and gas insurance claims platform. The
result is an independent educational simulation for fictional Honrado LNG
Limited (H-LNG), built entirely with synthetic policies, assets, incidents,
evidence and claims.

I planned the work before implementation and used the reviewed phases and
success criteria in [PLAN.md](PLAN.md), copied from the project's
`docs/PLAN.md`.

![H-LNG insurance claims dashboard](undercover.png)

## What I built

- A linked synthetic dataset covering property damage and machinery breakdown,
  business interruption, and third-party and environmental liability claims.
- A FastAPI and SQLite backend that serves the queue and full claim context,
  records public processing events, and maintains an audit trail.
- Deterministic settlement calculations that apply deductibles, limits,
  sublimits, waiting-period adjustments and prior payments using exact decimal
  arithmetic.
- Backend-enforced approval controls. Recommendations above USD 100,000 require
  authorised handler sign-off before a simulated payment can proceed.
- A LangChain claims agent that works one claim with
  `uv run -m agent CLM-1001`, or every waiting claim in queue order with
  `uv run -m agent`.
- A responsive React and TypeScript handler dashboard for the queue, claim
  context, evidence, policy terms, calculations, audit events, decisions and
  handler sign-off.
- Automatic dashboard refresh so queue and claim changes appear without a page
  reload.
- Clear separation between workflow stage and assessment outcome. For example,
  a referral is shown as "Referred for review", while an approval above the
  threshold is shown as "Handler sign-off required" and "Approval recommended".
- A single local reset command, `uv run -m backend.reset`, which stops this
  pilot's app processes, clears operational data and restarts the application.

## My takeaways

The most important lesson was that business controls belong in deterministic
backend code, not only in an agent prompt. The agent can recommend an approval,
but the backend independently calculates the settlement, checks the sign-off
threshold and blocks an invalid or premature payment.

I also learned that workflow state and business outcome are different concepts.
An approved claim can still be waiting for sign-off, and a referred claim is not
a decline. Modelling and presenting those concepts separately made the
dashboard much clearer for a handler.

Observable events are more useful than exposing private model reasoning. The
dashboard shows evidence checks, tool actions, decisions, calculations and
policy citations, giving the handler a useful audit trail without relying on
hidden chain-of-thought.

Planning with testable success criteria helped keep the build within the pilot
scope. Stub models made the agent workflow repeatable without model charges,
while API and component tests checked the safety boundaries and user-facing
states. Held-out evaluation decisions remain isolated from the runtime agent;
working software is not yet evidence that the agent's decisions are accurate.

Finally, small operational details matter. Automatic refresh, unambiguous
labels and one repeatable reset command made the pilot substantially easier to
demonstrate and understand.

## Validation and scope

The completed pilot passes 35 Python tests and 10 dashboard tests, together with
formatting, linting, type checking and the project's 80% coverage gates.
End-to-end browser automation was intentionally deferred for this pilot phase.

There are no real payments, live H-LNG systems, insurer integrations or external
communications. The pilot has no sign-in and must be treated only as a local
educational demonstration using synthetic data.
