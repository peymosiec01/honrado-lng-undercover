# Status

The Week 1 Day 3 pilot is implemented. UnderCover is an independent educational
simulation using synthetic H-LNG-inspired records; it is not an H-LNG system and
has no connection to an insurer, broker, operational system or payment network.

## What is built

- `data/`: linked synthetic entities, assets, policies, endorsements, incidents,
  evidence, handlers and six queue claims across all three coverage classes.
- `backend/`: FastAPI and SQLite queue, full claim context, public audit events,
  exact decimal settlement calculation, approve/decline/refer decisions,
  handler sign-off and backend-controlled simulated payment.
- `agent/`: the H-LNG Insurance Claims Agent built with LangChain `create_agent`.
  It accesses claim context and instructions only through backend API tools.
- `dashboard/`: a responsive React handler workspace with queue, claim detail,
  evidence, policy and financial views, processing activity, read-only agent
  instructions and material-settlement sign-off. The queue, selected claim and
  audit timeline refresh automatically while the page remains open.

The backend independently enforces the configurable USD 100,000 sign-off
threshold. A material approval cannot be paid until an authorised synthetic
handler signs off. Declines and referrals cannot be paid. All payments are
labelled and stored as simulations.

`data/evals/` remains outside the runtime allowlist, backend responses, agent
tools and prompts. The pilot agent does not use the claims manual.

## Install and run

From PowerShell at the repository root:

```powershell
uv sync
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`. The backend is at `http://localhost:8000`.

In a second PowerShell terminal, process one existing claim:

```powershell
uv run -m agent CLM-1001
```

Process every waiting claim in queue order:

```powershell
uv run -m agent
```

The live agent requires `OPENROUTER_API_KEY` in `.env`. It uses
`openai/gpt-6-luna` with low reasoning effort by default, or `MODEL_NAME` when
set. A live run can incur provider charges. Automated tests use stub models and
make no model calls.

## Check the pilot

End-to-end browser automation is deferred for this pilot phase. Run the required
model-free checks with:

```powershell
npm.cmd run check:python
npm.cmd run check:ts
```

The Python command runs Ruff, Pyright and Pytest with 80% coverage. The
TypeScript command runs Prettier, ESLint, TypeScript and Vitest with 80%
coverage.

## Reset local operational state

Stop the development servers, verify the command is being run from this
repository, then remove only the ignored local database:

```powershell
Remove-Item -LiteralPath .\undercover.db
```

The next backend start recreates the database from `data/`. This removes local
decisions, audit events, sign-offs and simulated payments; it does not change the
source fixtures.

## Pilot limitations

There is no sign-in, real payment, live H-LNG data, external communication,
claims-manual retrieval, production deployment or automated legal,
engineering, environmental or safety determination. Material or ambiguous
matters are referred for human or specialist review. Later course briefs are
not implemented.
