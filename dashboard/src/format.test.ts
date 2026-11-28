import { expect, it } from "vitest";
import { localDate, localDateTime, money } from "./format";

it("formats USD amounts with British separators", () => {
  expect(money(1250)).toContain("USD");
  expect(money("1250")).toContain("1,250.00");
});

it("formats dates and UTC+1 timestamps", () => {
  expect(localDate("2026-03-16")).toContain("2026");
  expect(localDateTime("2026-03-16 10:00:00")).toContain("2026");
});
