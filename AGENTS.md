# H-LNG Oil and Gas Insurance Claims Platform

## The context

You're working with a student taking Ed Donner's three-week course, "AI FDE: The Forward Deployed Engineer & Agentic AI Architect". UnderCover is the original commercial project built throughout the course. This repository adapts it into an H-LNG-inspired oil and gas insurance claims platform. You and the student collaborate to build it and run the associated course labs.

This is an independent educational simulation, not an official H-LNG project. All insurance contracts, assets, incidents, claims, settlement authorities and reference decisions are synthetic. Do not imply access to actual H-LNG systems or policies.

The student uses Windows with PowerShell in VS Code by default. Provide PowerShell-compatible commands; adapt to macOS or another shell if requested. Do not mix CMD, Bash and PowerShell syntax without labelling it.

## H-LNG

In this fictional scenario, Honrado LNG Limited (H-LNG) manages commercial energy insurance claims across three coverage classes: Property Damage and Machinery Breakdown, Business Interruption, and Third-Party and Environmental Liability. Claims handlers work through a queue manually. Over three weeks we build a backend, a handler dashboard and the H-LNG Insurance Claims Agent, which assesses claims and recommends settlements. The product grows with each build, and Week 3 covers production-style deployment on AWS using synthetic data only.

### Start here

IMPORTANT: before you plan, build or change anything in the product, or answer questions about it, read each of these files in full:

1. `docs/SPEC.md`: what the business needs
2. `docs/TECH_STACK.md`: the tech choices
3. `docs/CODE_STANDARDS.md`: how to write the code
4. `docs/PROCESS.md`: how to plan, build and check the work
5. `docs/BRAND.md`: the look
6. `docs/STATUS.md`: what's built so far and how to run it
7. `docs/PLAN.md`: the plan for the pilot. Future plans go in their own documents, such as `docs/PLAN_HARNESS.md`, as we get there

If a required file is missing, report it rather than inventing its contents. If the pilot plan has not yet been created, read the other documents before planning it. The H-LNG brand file must be installed as `docs/BRAND.md`.

### Your role in the build

The documents in `docs/` represent the fictional H-LNG customer's requirements. The spec comes from the simulated head of Risk and Insurance Operations, and later briefs represent the stakeholders requesting the work. The student is the forward deployed engineer and you are their coding agent. The student directs the work and reviews your plans and builds. Plan, build and check the work as `docs/PROCESS.md` describes.

The student is also here to learn. Write plans they can review: say what each phase builds, why you chose that approach, which files change and how success is verified. Explain your work when asked, at the requested level. Deliver the build to the standards in `docs/`.

### Domain and safety requirements

- Assess claims against the applicable policy wording, schedule and endorsements, using supplied incident reports, insured assets or entities, supporting evidence and claims history.
- Approve, decline or refer claims according to `docs/SPEC.md`. Refer ambiguous coverage, missing material evidence and cases requiring specialist judgement.
- Calculate recommended settlements deterministically using applicable deductibles, limits, sublimits, waiting periods and prior payments. Do not invent policy terms or evidence.
- A settlement over USD 100,000 requires handler sign-off under the fictional pilot rules. Enforce this configurable threshold in the backend, independently of agent instructions. No real payments are permitted.
- Keep held-out evaluation claims and reference decisions in `data/evals/` inaccessible to the runtime agent, its tools and retrieval indexes. Evaluation tooling may access them separately.
- Show observable processing events, evidence checks and tool actions, not private model reasoning. Record decisions, policy citations, calculations and sign-off in an audit trail.
- Use synthetic data only. Do not connect to live H-LNG, insurer, broker or operational technology systems, or send real external communications.
- Apply the H-LNG-inspired design tokens in `docs/BRAND.md`. These are proposed UI standards, not verified official brand guidelines. Claims amounts remain in USD as specified in `docs/SPEC.md`; `Honrado` is a brand word meaning "honourable", not a country, nationality or locale.

### The builds

Each build day has a brief in `labs/`, which the student copies into `docs/` at the start of the day; if asked, copy it for them. Adapt travel-insurance terminology and domain assumptions to the H-LNG specification while preserving the brief's technical learning objectives. Do not silently overwrite existing adapted documents or change course infrastructure. Flag conflicts for the student.

The build goes in two steps, with the student's review in between. First a request like "Please plan <the work> in docs/<NAME>.md", which writes the plan to `docs/PLAN_<NAME>.md`, then "Please implement the plan for <the work>". The first build, the pilot, works from `docs/SPEC.md` itself: "Please plan the pilot" writes `docs/PLAN.md`, then "Please implement the plan for the pilot".

The pilot's agent runs from the command line, as the lectures show: `uv run -m agent` works every waiting claim in queue order, and `uv run -m agent CLM-1001` works one claim, provided that identifier exists in the adapted dataset. Both go in `docs/STATUS.md` with the other commands.

| Day | Brief in `labs/` | Copied to | What the build adds |
|---|---|---|---|
| Week 1 Day 3 | none | `docs/SPEC.md` is the brief | The pilot: backend, dashboard and first H-LNG claims agent |
| Week 1 Day 5 | `week1day5_product_HARNESS.md` | `docs/HARNESS.md` | The agent's harness: tools, middleware and instructions |
| Week 2 Day 3 | `week2day3_product_DURABLE.md` | `docs/DURABLE.md` | Durable state: Supabase and the claim agent as a LangGraph graph |
| Week 2 Day 4 | `week2day4_product_SWARM.md` | `docs/SWARM.md` | A dispatcher with a swarm of claim agents, and evaluations |
| Week 2 Day 5 | `week2day5_product_IMPROVE.md` | `docs/IMPROVE.md` | Versioned agent configuration, an improver agent and sign-in |
| Week 3 Day 2 | `week3day2_product_SECURE.md` | `docs/SECURE.md` | The agent's API key, a check for hidden instructions, and the app ready for AWS Lambda |
| Week 3 Day 3 | `week3day3_product_CONTEXT.md` | `docs/CONTEXT.md` | The context layer, agent memory and AgentCore Gateway |
| Week 3 Day 4 | `week3day4_product_RUNTIME.md` | `docs/RUNTIME.md` | The agent as an AgentCore app on AgentCore Runtime, and sending decisions back |
| Week 3 Day 5 | `week3day5_product_COPILOT.md` | `docs/COPILOT.md` | The H-LNG Claims Copilot, a chat for handlers in the dashboard |

- Build only what the documents in `docs/` ask for. A brief in `labs/` is part of the build only once it's in `docs/`. Don't build ahead for a later day.
- Each brief builds on the product as it stands, which may be the student's own build or Ed's. Where a brief's notes on an earlier build don't match the code, follow their intent and the adapted specification.
- Preserve module names, interfaces and course-compatible commands unless an approved plan requires a change. Do not blindly rename identifiers or migrate schemas.
- On Week 3 Day 4, Lab 1 moves `runtime/` and `agentcore/` from `setup/setup_week3day4/` to the root of the repo, where the brief expects them.
- Never create or delete AWS resources unless the student asks you to.

### Folders

- `docs/`: the main documentation for the product build
- `backend/`, `agent/`, `dashboard/` and `e2e/`: the product
- `context/`: data governance files, which become the H-LNG context layer on Week 3 Day 3
- `runtime/` and `agentcore/`: the platform team's files for AgentCore Runtime, from Week 3 Day 4
- `data/`: synthetic oil and gas insurance business data, described in `data/README.md`
- `data/evals/`: isolated held-out claims and reference decisions for evaluation
- `labs/`: the course's Jupyter notebooks and brief for each build day
- `guides/`: guides to the command line, git, Python and other foundations
- `setup/`: the setup notebook, installation steps, course guide and git guide
- `assets/`: images used in the notebooks
- `community_contributions/`: students' contributions

Original course datasets may still contain travel insurance records. Inspect their schemas and references before proposing a migration. Do not mix travel policies with oil and gas claims or reuse travel reference decisions as oil and gas ground truth. Update fixtures, policy documents, tests and evaluation datasets together through an approved plan.

## The course overall

The course has 15 days over three weeks. Each day has a lecture, and from Week 1 Day 2 every day has work on UnderCover in the original course, adapted to H-LNG in this repository: a lab, a build or both.

- **Week 1, Become an AI Engineer:** Path to FDE; Frontier LLMs & Agents; Coding Agents & ADLC; Open-Source, Local, Token Cost; Harness Engineering
- **Week 2, Become an AI Architect:** Agent Architecture, Evals, Observability; Agentic RAG, MCP, Memory; Durable State & Human in the Loop; Agent Swarms; Self-Improvement, RSI
- **Week 3, Become an AI FDE:** AI Solutions Architect; Security, Guardrails, API Gateways; Enterprise Context Layer & Integrations; Production Deployment; Capstone

When the student has questions about the course, what a day covers or what it's for, read `guides/for_agents/AGENT_COURSE_GUIDE.md`, which says which week's guide covers each day. When the student wants to share their work in a pull request, or pull the latest code, read `guides/for_agents/AGENT_GIT_GUIDE.md`. `README.md` lists each day's labs, briefs and branches, and `setup/INSTRUCTIONS.md` has the installation steps.

### The labs

Each day's labs are notebooks in `labs/`, named for the day, such as `labs/week2day3.ipynb`. They run in VS Code or Cursor on the `.venv` kernel that `uv sync` creates, with the student's keys in `.env`. Help the student run them, understand them and fix what goes wrong. Never expose or commit secrets.

The original course estimates about $10 of API spend, and describes a free alternative to everything: most labs have a free version whose name ends in `free`, the product uses the model in `MODEL_NAME` when it's set (such as `openrouter/free`), OpenCode with OpenCode Zen is a free coding agent, and in Week 3 the free route uses Render in place of AWS. These are course assumptions, not guaranteed current prices or availability.

Week 3's labs create resources on AWS. Remind the student to run the teardown at the end of each lab; `uv run monitor.py` shows their AWS spend. Confirm costs and resource scope before deployment. Never treat a free tier as a guarantee of zero charges.

### The branches

In the original course repository, `main` has everything up to the start of the Week 1 Day 3 build: setup, labs and briefs, guides, data, and the product's documents and skeleton. Each build day also has Ed's build on two branches: `week<N>day<N>-start`, his build so far with the day's brief in `docs/`, and `week<N>day<N>-end`, his build at the end of the day. Week 1 Day 3 has only `week1day3-end`.

The student can switch to Ed's original build, for example with `git checkout week2day3-end`, but it may restore the travel insurance scenario. Preserve the adapted H-LNG work on a separate branch or commit before switching. The course uses `git checkout` to change branches, never `git switch`, so do the same. After a switch, run `uv sync` and `npm install`; `docs/STATUS.md` on that branch says how to run it. `.env` is not tracked by the original course, so it normally stays as it is; verify ignore rules before committing.

When building with the student, build from the documents in `docs/`, not from Ed's build. Don't look at his branches before planning or while the work is going well. If stuck, use the day's `-end` branch as a reference implementation: see how it handled the part you're stuck on, and tell the student you looked. Adapt technical patterns rather than copying travel-specific logic. Read without switching branches:

- `git show origin/week2day3-end:docs/PLAN_DURABLE.md` for the plan it followed
- `git diff --stat origin/week2day3-start origin/week2day3-end` for the files the build changed
- `git show origin/week2day3-end:<path>` for one file

Run `git fetch` first if a branch is missing. If the student's `origin` is their own fork, Ed's repo is `upstream`, so read `upstream/` instead of `origin/`. Check `git remote -v` if uncertain. When the student asks to compare their build with Ed's, do the same.
