import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Card } from "../components/Card";
import { enterUp } from "../components/motion";
import { SceneLayout } from "../components/SceneLayout";
import { useReveal } from "../lesson/context";
import type { CodeVisual } from "../lesson/types";
import { type TokenKind, tokenizeLine } from "../text/highlight";
import { colors, fonts } from "../theme/tokens";

const TOKEN_COLORS: Record<TokenKind, string> = {
  comment: "#6B7699",
  string: "#86EFAC",
  number: "#FCD34D",
  keyword: "#C4B5FD",
  function: colors.cyan,
  plain: "#E2E8F0",
};

const FILE_NAMES: Record<CodeVisual["language"], string> = {
  python: "server_script.py",
  javascript: "client_script.js",
  json: "data.json",
  bash: "terminal",
  sql: "query.sql",
  jinja: "print_format.html",
};

/** Editor window: lines type in, then the lines being explained are highlighted. */
export const CodeScene: React.FC<{ visual: CodeVisual }> = ({ visual }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const reveal = useReveal();
  const lines = visual.code.split("\n");
  const typedBy = reveal.atFraction(0.45);
  const highlightAt = typedBy + 8;
  const fontSize = lines.length > 12 ? 24 : 30;

  return (
    <SceneLayout heading={visual.heading}>
      <div style={{ width: "100%", display: "flex", justifyContent: "center", alignItems: "center" }}>
        <Card style={{ width: 1400, overflow: "hidden", background: "#0B1229", ...enterUp(frame, fps, 0, 30) }}>
          <div
            style={{
              height: 54,
              display: "flex",
              alignItems: "center",
              gap: 12,
              padding: "0 22px",
              background: colors.navy800,
              borderBottom: `1px solid ${colors.hairline}`,
              fontFamily: `"${fonts.latin}", sans-serif`,
              fontSize: 19,
              color: colors.textMuted,
            }}
          >
            {["#F87171", "#FBBF24", "#34D399"].map((c) => (
              <div key={c} style={{ width: 13, height: 13, borderRadius: "50%", background: c, opacity: 0.85 }} />
            ))}
            <span style={{ marginLeft: 16, color: colors.text, fontWeight: 600 }}>{FILE_NAMES[visual.language]}</span>
            <span style={{ marginLeft: "auto", textTransform: "uppercase", letterSpacing: 2, fontSize: 16 }}>
              {visual.language}
            </span>
          </div>
          <div dir="ltr" style={{ padding: "22px 0", fontFamily: fonts.mono, fontSize, lineHeight: 1.65 }}>
            {lines.map((line, i) => {
              const lineNo = i + 1;
              const at = reveal.start + ((typedBy - reveal.start) * i) / Math.max(lines.length, 1);
              const shown = interpolate(frame, [at, at + 6], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              });
              const isHighlighted = visual.highlight_lines.includes(lineNo);
              const hl = isHighlighted
                ? interpolate(frame, [highlightAt, highlightAt + 10], [0, 1], {
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  })
                : 0;
              const dim = visual.highlight_lines.length > 0 && !isHighlighted ? 1 - 0.45 * interpolate(frame, [highlightAt, highlightAt + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
              return (
                <div
                  key={`${lineNo}-${line}`}
                  style={{
                    display: "flex",
                    opacity: shown * dim,
                    background: `rgba(34,211,238,${0.12 * hl})`,
                    borderLeft: `4px solid rgba(34,211,238,${hl})`,
                    padding: "0 28px 0 20px",
                    minHeight: fontSize * 1.65,
                  }}
                >
                  <span style={{ width: 48, color: colors.textSubtle, textAlign: "right", marginRight: 26, flexShrink: 0 }}>
                    {lineNo}
                  </span>
                  <span style={{ whiteSpace: "pre" }}>
                    {tokenizeLine(line, visual.language).map((tok, k) => (
                      <span
                        key={`${k}-${tok.text}`}
                        style={{ color: TOKEN_COLORS[tok.kind], fontStyle: tok.kind === "comment" ? "italic" : "normal" }}
                      >
                        {tok.text}
                      </span>
                    ))}
                  </span>
                </div>
              );
            })}
          </div>
        </Card>
      </div>
    </SceneLayout>
  );
};
