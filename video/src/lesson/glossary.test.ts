import assert from "node:assert/strict";
import { test } from "node:test";
import { mentionsTerm } from "./glossary.ts";

test("matches whole terms only", () => {
  assert.equal(mentionsTerm("ERPNext ایک ERP سسٹم ہے", "ERP"), true);
  assert.equal(mentionsTerm("ERPNext کیا ہے؟", "ERP"), false);
  assert.equal(mentionsTerm("یہ open source ہے", "Open Source"), true);
  assert.equal(mentionsTerm("یہ cloud-ready ہے", "Cloud-ready"), true);
  assert.equal(mentionsTerm("vendor lock-in نہیں", "Vendor Lock-in"), true);
  assert.equal(mentionsTerm("a.b", "a+b"), false);
});
