import { expect, it } from "vitest";
import { localDate, localDateTime, money } from "./format";

it("formats USD amounts for the Nigerian locale", () => {
  expect(money(1250)).toContain("USD");
  expect(money("1250")).toContain("1,250.00");
});

it("formats dates and WAT timestamps", () => {
  expect(localDate("2026-03-16")).toContain("2026");
  expect(localDateTime("2026-03-16 10:00:00")).toContain("2026");
});
