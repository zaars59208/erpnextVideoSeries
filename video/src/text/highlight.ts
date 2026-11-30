/**
 * Minimal, dependency-free syntax highlighter for short teaching snippets.
 * It only needs to look right for 3-15 line examples, not parse full programs.
 */

export type TokenKind = "comment" | "string" | "number" | "keyword" | "function" | "plain";
export type Token = { text: string; kind: TokenKind };

const KEYWORDS: Record<string, ReadonlySet<string>> = {
  python: new Set([
    "def", "return", "if", "elif", "else", "for", "while", "in", "import", "from", "as", "class",
    "True", "False", "None", "and", "or", "not", "with", "try", "except", "raise", "pass", "lambda",
  ]),
  javascript: new Set([
    "const", "let", "var", "function", "return", "if", "else", "for", "of", "in", "new", "class",
    "import", "from", "export", "true", "false", "null", "await", "async", "frappe",
  ]),
  sql: new Set(["SELECT", "FROM", "WHERE", "AND", "OR", "ORDER", "BY", "GROUP", "LIMIT", "JOIN", "ON", "AS"]),
  bash: new Set(["sudo", "cd", "export", "if", "then", "fi"]),
  json: new Set(["true", "false", "null"]),
  jinja: new Set(["if", "endif", "for", "endfor", "in", "set"]),
};

const TOKEN_RE =
  /(#.*$|\/\/.*$|--.*$)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|(\s+|.)/g;

export const tokenizeLine = (line: string, language: string): Token[] => {
  const keywords = KEYWORDS[language] ?? new Set<string>();
  const out: Token[] = [];
  for (const m of line.matchAll(TOKEN_RE)) {
    const [text, comment, str, num, word] = m;
    if (comment && !(language === "json")) out.push({ text, kind: "comment" });
    else if (str) out.push({ text, kind: "string" });
    else if (num) out.push({ text, kind: "number" });
    else if (word) {
      const next = line.slice((m.index ?? 0) + text.length).trimStart();
      out.push({
        text,
        kind: keywords.has(word) ? "keyword" : next.startsWith("(") ? "function" : "plain",
      });
    } else out.push({ text, kind: "plain" });
  }
  return out;
};
