import test from "node:test";
import assert from "node:assert/strict";
import { canBook, canCancel, requestFilters, due } from "../src/rules.js";

const event = { starts_at: "2031-04-02T12:00:00Z", seats_available: 2 };
const start = Date.parse(event.starts_at);
test("booking closes at the exact start or when sold out", () => {
  assert.equal(canBook(event, start - 1), true);
  assert.equal(canBook(event, start), false);
  assert.equal(canBook({ ...event, seats_available: 0 }, start - 1), false);
});
test("cancellation requires a confirmed future receipt", () => {
  assert.equal(canCancel({ ...event, status: "confirmed" }, start - 1), true);
  assert.equal(canCancel({ ...event, status: "confirmed" }, start), false);
  assert.equal(canCancel({ ...event, status: "cancelled" }, start - 1), false);
});
test("date filters include the whole selected local day and keep a zero price", () => {
  const q = requestFilters({
    name: " ",
    venue: "Hall",
    date_from: "2031-04-02",
    date_to: "2031-04-02",
    price_min: "0",
  });
  assert.equal(
    q.get("date_from"),
    new Date(2031, 3, 2, 0, 0, 0, 0).toISOString(),
  );
  const end = new Date(2031, 3, 2, 23, 59, 59, 999)
    .toISOString()
    .replace(".999Z", ".999999Z");
  assert.equal(q.get("date_to"), end);
  assert.equal(q.get("price_min"), "0");
  assert.equal(q.has("name"), false);
});
test("ticket totals preserve hundredths", () => {
  assert.equal(due("199.95", 2), 399.9);
  assert.equal(due("0.10", 3), 0.3);
});
