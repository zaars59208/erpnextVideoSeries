/**
 * Bidi helpers - TypeScript twin of src/evf/text/urdu.py (keep them in sync;
 * both have tests with the same cases).
 *
 * Urdu sentences embed English ERPNext terms ("Sales Invoice") and numbers.
 * Wrapping each LTR run in LRI…PDI stops the browser from reordering words
 * or moving punctuation to the wrong side.
 */

export const LRI = "\u2066";
export const PDI = "\u2069";
export const RLM = "\u200F";

const LTR_RUN = /[A-Za-z0-9][A-Za-z0-9 .,:/_\-+&%#@()']*[A-Za-z0-9)%]|[A-Za-z0-9]/g;
const URDU_CHAR = /[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/;

export const containsUrdu = (text: string): boolean => URDU_CHAR.test(text);

export const isolateLtrRuns = (text: string): string => {
  if (text.includes(LRI) || text.includes(PDI)) return text;
  return text.replace(LTR_RUN, (run) => `${LRI}${run}${PDI}`);
};
