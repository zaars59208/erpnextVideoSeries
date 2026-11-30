import assert from "node:assert/strict";
import { test } from "node:test";
import { tokenizeLine } from "./highlight.ts";

const kinds = (line: string, lang = "python") =>
  tokenizeLine(line, lang)
    .filter((t) => t.text.trim())
    .map((t) => `${t.kind}:${t.text}`);

test("python keywords, functions, strings and numbers", () => {
  assert.deepEqual(kinds('if doc.grand_total > 500000:'), [
    "keyword:if",
    "plain:doc",
    "plain:.",
    "plain:grand_total",
    "plain:>",
    "number:500000",
    "plain::",
  ]);
  assert.deepEqual(kinds('frappe.throw("Manager approval")').slice(2), [
    "function:throw",
    "plain:(",
    'string:"Manager approval"',
    "plain:)",
  ]);
});

test("comments run to the end of the line", () => {
  assert.deepEqual(kinds("LIMIT = 5  # Rs."), ["plain:LIMIT", "plain:=", "number:5", "comment:# Rs."]);
});

test("tokens reassemble the original line", () => {
  const line = 'const x = await frappe.call("ping"); // ok';
  assert.equal(tokenizeLine(line, "javascript").map((t) => t.text).join(""), line);
});
