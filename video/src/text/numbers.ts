/** Parsed display number, e.g. "2,500+" -> { value: 2500, decimals: 0, prefix: "", suffix: "+" }. */
export type DisplayNumber = { value: number; decimals: number; prefix: string; suffix: string };

/** Returns null when the text has no leading number (e.g. "Lahore"). */
export const parseDisplayNumber = (text: string): DisplayNumber | null => {
  const m = /^([^\d-]*)(-?\d[\d,]*(?:\.\d+)?)(.*)$/.exec(text.trim());
  if (!m) return null;
  const raw = (m[2] ?? "").replace(/,/g, "");
  const value = Number(raw);
  if (!Number.isFinite(value)) return null;
  const decimals = raw.includes(".") ? (raw.split(".")[1] ?? "").length : 0;
  return { value, decimals, prefix: m[1] ?? "", suffix: m[3] ?? "" };
};
