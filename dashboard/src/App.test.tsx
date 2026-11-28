import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";
import type {
  ClaimDetail,
  ClaimStatus,
  DecisionOutcome,
  QueueClaim,
} from "./types";

type FetchInput = string | URL | Request;

function detail(status: ClaimStatus = "waiting"): ClaimDetail {
  return {
    claim_id: "CLM-1001",
    summary: "Loading arm actuator fracture",
    submitted_on: "2026-03-16",
    amount_claimed: 125_000,
    currency: "USD",
    status,
    sign_off_threshold: 100_000,
    coverage_class: { name: "Property Damage and Machinery Breakdown" },
    entity: {
      name: "Honrado LNG Operations Limited",
      entity_type: "operator",
      location: "Honrado Island",
    },
    asset: {
      name: "Loading Jetty Transfer Arm LA-07",
      asset_type: "marine loading infrastructure",
      location: "Terminal",
      insured_value: 2_500_000,
    },
    policy: {
      policy_number: "SYN-PM-2026-001",
      effective_from: "2026-01-01",
      effective_to: "2026-12-31",
      limit: 10_000_000,
      deductible: 50_000,
      sublimit: 2_000_000,
      waiting_period_hours: 0,
      endorsements: [],
    },
    incident: {
      occurred_at: "2026-03-14T09:20:00+01:00",
      location: "Honrado LNG Marine Terminal",
      summary: "Actuator fractured",
      details: "The component fractured suddenly.",
      initial_cause: "Sudden fracture",
    },
    supporting_documents: [
      {
        document_id: "DOC-1001-A",
        name: "Engineering inspection report",
        document_type: "engineering_report",
        content: "Sudden damage confirmed.",
      },
    ],
    decision: null,
    calculation: null,
    sign_off: null,
    payment: null,
  };
}

function queue(
  status: ClaimStatus = "waiting",
  decision: DecisionOutcome | null = null,
): QueueClaim[] {
  return [
    {
      claim_id: "CLM-1001",
      queue_position: 1,
      summary: "Loading arm actuator fracture",
      coverage_class: "Property Damage and Machinery Breakdown",
      amount_claimed: 125_000,
      currency: "USD",
      status,
      decision,
    },
  ];
}

function json(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function pathOf(input: FetchInput): string {
  if (typeof input === "string") return input;
  return input instanceof URL ? input.href : input.url;
}

function mockApi(claim = detail()) {
  const calls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn((input: FetchInput, init?: RequestInit) => {
      const path = pathOf(input);
      calls.push(`${init?.method ?? "GET"} ${path}`);
      if (path === "/api/claims")
        return Promise.resolve(
          json(queue(claim.status, claim.decision?.decision ?? null)),
        );
      if (path === "/api/agent/instructions")
        return Promise.resolve(
          json({ instructions: "Use supplied evidence only." }),
        );
      if (path.endsWith("/audit"))
        return Promise.resolve(
          json([
            {
              event_id: 1,
              event_type: "status",
              message: "Claim processing started",
              details: {},
              created_at: "2026-03-16 10:00:00",
            },
          ]),
        );
      if (path.endsWith("/sign-off"))
        return Promise.resolve(
          json({
            ...claim,
            status: "decided",
            sign_off: { handler_name: "Amaka Okafor", note: "Reviewed" },
          }),
        );
      return Promise.resolve(json(claim));
    }),
  );
  return calls;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

it("loads the queue, full claim and activity", async () => {
  mockApi();
  render(<App />);
  expect(
    await screen.findByRole("heading", {
      name: "Loading arm actuator fracture",
    }),
  ).toBeDefined();
  expect(screen.getByText("Honrado LNG Operations Limited")).toBeDefined();
  expect(screen.getByText("Loading Jetty Transfer Arm LA-07")).toBeDefined();
  expect(screen.getByText("Engineering inspection report")).toBeDefined();
  expect(screen.getByText("Claim processing started")).toBeDefined();
  expect(screen.getAllByText("USD 125,000.00").length).toBeGreaterThan(0);
});

it("shows read-only agent instructions", async () => {
  mockApi();
  render(<App />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Agent instructions" }),
  );
  expect(
    screen.getByRole("heading", { name: "Agent instructions" }),
  ).toBeDefined();
  expect(screen.getByText("Use supplied evidence only.")).toBeDefined();
});

it("shows an empty queue", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: FetchInput) =>
      pathOf(input) === "/api/claims"
        ? Promise.resolve(json([]))
        : Promise.resolve(json({ instructions: "Rules" })),
    ),
  );
  render(<App />);
  expect(
    await screen.findByText("There are no claims in the queue."),
  ).toBeDefined();
  expect(
    screen.getByText("Select a claim when one enters the queue."),
  ).toBeDefined();
});

it("shows a service error", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  render(<App />);
  expect(await screen.findByRole("alert")).toBeDefined();
  expect(
    screen.getByText("The claims service is unavailable. Try again shortly."),
  ).toBeDefined();
});

it("signs off a material recommendation and refreshes activity", async () => {
  const material = detail("waiting_for_sign_off");
  material.decision = {
    decision: "approve",
    recommended_settlement: 1_200_000,
    explanation: "Covered damage. Calculation verified.",
    policy_citations: ["Section 2"],
    evidence: ["Report"],
    referral_requirements: [],
  };
  material.calculation = {
    eligible_loss: "1250000",
    waiting_period_adjustment: "0",
    deductible: "50000",
    sublimit: "2000000",
    available_limit: "10000000",
    recommended_settlement: "1200000",
    formula: "formula",
  };
  const calls = mockApi(material);
  render(<App />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Sign off recommendation" }),
  );
  expect(screen.getAllByText("Approval recommended").length).toBeGreaterThan(0);
  expect(await screen.findByText("Signed off by Amaka Okafor.")).toBeDefined();
  expect(
    calls.some((call) => call === "POST /api/claims/CLM-1001/sign-off"),
  ).toBe(true);
});

it("shows a failed sign-off without changing the claim", async () => {
  const material = detail("waiting_for_sign_off");
  mockApi(material);
  const fetchMock = vi.mocked(fetch);
  fetchMock.mockImplementationOnce(() =>
    Promise.resolve(json(queue(material.status))),
  );
  render(<App />);
  await screen.findByRole("button", { name: "Sign off recommendation" });
  fetchMock.mockRejectedValueOnce(new Error("failed"));
  fireEvent.click(
    screen.getByRole("button", { name: "Sign off recommendation" }),
  );
  expect(await screen.findByRole("alert")).toBeDefined();
});

it("automatically refreshes a waiting claim and queue when a decision arrives", async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  const liveClaim = detail("waiting");
  const calls = mockApi(liveClaim);
  render(<App />);
  await screen.findByText("Claim processing started");
  liveClaim.status = "decided";
  liveClaim.decision = {
    decision: "decline",
    recommended_settlement: 0,
    explanation:
      "The loss is excluded. The evidence confirms the excluded cause.",
    policy_citations: ["Section 7"],
    evidence: ["Engineering inspection report"],
    referral_requirements: [],
  };
  await vi.advanceTimersByTimeAsync(1100);
  await waitFor(() => {
    expect(
      calls.filter((call) => call.endsWith("/audit")).length,
    ).toBeGreaterThan(1);
    expect(
      calls.filter((call) => call === "GET /api/claims").length,
    ).toBeGreaterThan(1);
  });
  expect(screen.getAllByText("Declined").length).toBeGreaterThan(0);
  expect(screen.getAllByText("Closed - declined").length).toBeGreaterThan(0);
});

it("shows a completed referral as referred for review rather than decided", async () => {
  const referred = detail("decided");
  referred.decision = {
    decision: "refer",
    recommended_settlement: 0,
    explanation:
      "Specialist review is required. The claim remains open for review.",
    policy_citations: ["Section 5"],
    evidence: ["Environmental report"],
    referral_requirements: ["Environmental specialist assessment"],
  };
  mockApi(referred);
  render(<App />);
  expect(await screen.findByText("Referred for review")).toBeDefined();
  expect(
    await screen.findByRole("heading", { name: "Assessment outcome" }),
  ).toBeDefined();
  expect(screen.getAllByText("Referred").length).toBeGreaterThan(0);
  expect(
    screen.getByText(
      "Referred, not declined. Human or specialist review is required.",
    ),
  ).toBeDefined();
  expect(screen.getByText("Not applicable")).toBeDefined();
  expect(
    screen.getByText(
      "A settlement calculation is not applicable to this outcome.",
    ),
  ).toBeDefined();
});
