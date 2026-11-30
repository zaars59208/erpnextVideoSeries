import assert from "node:assert/strict";
import { test } from "node:test";
import { parseDisplayNumber } from "./numbers.ts";

test("parses numbers with grouping, prefix and suffix", () => {
  assert.deepEqual(parseDisplayNumber("2,500+"), { value: 2500, decimals: 0, prefix: "", suffix: "+" });
  assert.deepEqual(parseDisplayNumber("Rs. 1,250.50"), {
    value: 1250.5,
    decimals: 2,
    prefix: "Rs. ",
    suffix: "",
  });
  assert.deepEqual(parseDisplayNumber("22.5%"), { value: 22.5, decimals: 1, prefix: "", suffix: "%" });
});

test("returns null for non-numeric text", () => {
  assert.equal(parseDisplayNumber("Lahore"), null);
  assert.equal(parseDisplayNumber(""), null);
});
