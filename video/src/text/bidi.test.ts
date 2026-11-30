// Run with `npm test` (Node's built-in test runner + native TS type stripping).
import assert from "node:assert/strict";
import { test } from "node:test";
import { containsUrdu, isolateLtrRuns, LRI, PDI } from "./bidi.ts";

test("detects Urdu", () => {
  assert.equal(containsUrdu("ERPNext کیا ہے؟"), true);
  assert.equal(containsUrdu("What is ERPNext?"), false);
});

test("isolates English terms and numbers", () => {
  const out = isolateLtrRuns("اب Sales Invoice میں 1,500 روپے لکھیں");
  assert.ok(out.includes(`${LRI}Sales Invoice${PDI}`));
  assert.ok(out.includes(`${LRI}1,500${PDI}`));
  assert.equal(out.replaceAll(LRI, "").replaceAll(PDI, ""), "اب Sales Invoice میں 1,500 روپے لکھیں");
});

test("is idempotent", () => {
  const once = isolateLtrRuns("Item Code درج کریں");
  assert.equal(isolateLtrRuns(once), once);
});

test("keeps the Urdu question mark outside the isolate", () => {
  const out = isolateLtrRuns("ERPNext کیا ہے؟");
  assert.ok(out.startsWith(`${LRI}ERPNext${PDI}`));
  assert.ok(out.endsWith("؟"));
});
