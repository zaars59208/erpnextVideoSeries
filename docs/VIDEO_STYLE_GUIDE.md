# Video Style Guide & Brand Usage

The goal is a premium technology-course look, not slides. The tokens in
`video/src/theme/tokens.ts` are the only source of colours, type and motion values.

## 1. Brand architecture

| Role | Mark | Where it appears | Rules |
|---|---|---|---|
| **Producer** | WebPenter logo (`video/public/brand/webpenter-logo.webp`, green `#3DB44C`) | Opener ident (first 3 s), small corner bug during lessons *(Phase 2)*, end card, thumbnail badge | Shown as the original square tile with an 18% corner radius. WebPenter green appears only around WebPenter identity moments. |
| **Subject** | Official ERPNext logo (`video/public/brand/erpnext-logo.svg`, from the `frappe/erpnext` repository) | Course title card, thumbnails, “what we are learning” moments | **Never** modified, recoloured, outlined, cropped or animated by distortion (fade, scale and move only). Never used as our own branding. |

**Hard rules (from [Frappe's trademark policy](https://docs.frappe.io/legal/others/license-and-trademark), checked 2026-12-01):**

1. Never combine the ERPNext logo with WebPenter's logo in one lockup. The two marks are not shown touching, framed together or merged. In the opener they appear in **separate acts**.
2. Never suggest the course is official, certified or endorsed by Frappe. Avoid words like “Official ERPNext Course” and “Certified”.
3. Every video description and the end card carry this notice:
   > ERPNext and the ERPNext logo are trademarks of Frappe Technologies Pvt. Ltd. This course is
   > produced independently by WebPenter and is not affiliated with or endorsed by Frappe.
4. The series name describes the subject (“ERPNext Urdu Course by WebPenter”). Do not use “ERPNext” in a company, product or channel name without Frappe's written permission.

## 2. Colour

| Token | Hex | Use |
|---|---|---|
| `navy900` | `#0A1024` | Canvas (with the radial gradient to `navy700` / `navy950`) |
| `text` / `textMuted` / `textSubtle` | `#FFFFFF` / `#A9B4D0` / `#6B7699` | Headline / body / credits |
| `cyan` | `#22D3EE` | Primary accent: highlights, active step, progress |
| `violet` | `#8B5CF6` | Secondary accent: gradients, contrast pairs |
| `success` / `warning` / `danger` | `#34D399` / `#FBBF24` / `#F87171` | Status only (correct quiz answer, warnings) |
| `webpenterGreen` | `#3DB44C` | Producer moments only |

Accent rule: at most **one** accent dominates a scene, and the cyan→violet gradient is reserved for rules,
progress and key emphasis.

## 3. Typography

- **Urdu:** Noto Nastaliq Urdu, line height 1.85–2.0 (Nastaliq clips otherwise), right-aligned in
  body text and centred in titles. Always rendered through `<UrduText>`, which sets `dir="rtl"` and
  `lang="ur"` and isolates English runs.
- **Latin:** Inter 800 (display), 700 (headings), 500 (body).
- On-screen Urdu stays short (at most 70 characters per line; `evf validate` warns past that). The
  narration carries the detail.
- Official ERPNext terms stay in English on screen (`Sales Invoice`, `Item`, `Warehouse`), with
  the Urdu explanation beside or below.

## 4. Layout

- Canvas 1920×1080, title-safe margins of 120 px horizontal and 80 px vertical.
- Cards: `surface` fill, 1 px `hairline` border, 28 px radius, soft deep shadow.
- Background: the animated `Background` component (slow light fields and a faint grid). Never use a flat
  colour or a stock image.

## 5. Motion

| Principle | Implementation |
|---|---|
| Calm and confident, no bounce | `motion.spring` (critically damped) for content; `springSoft` (slight settle) for logos only |
| Enter fast, leave faster | Enter in about 18–26 frames, exit in about 12 frames |
| Stagger lists | 6 frames between items |
| One focal motion at a time | Never animate more than one major element at once |
| Transitions | Fade, slide, scale or wipe from the `Transition` enum. No spins, flips or 3D cubes. |

## 6. Scene vocabulary *(components arrive in Phase 2)*

Intro · Chapter · Title · BulletList · Comparison · Workflow · Diagram · BusinessExample ·
Dashboard · ScreenRecording · CodeExplanation · Quiz · Summary · Outro, plus overlays: LowerThird,
SubtitleOverlay, ProgressIndicator, AnimatedArrow, AnimatedIcon.

## 7. Audio

Final mix at −14 LUFS integrated and −1 dBTP. Music beds sit about 20 dB under the voice and duck
under narration. Sound effects are subtle UI ticks and whooshes only, never cartoon effects.

## 8. Al-Madina Auto Parts (the course's fictional business)

A Lahore auto-parts wholesaler and retailer: brake pads, filters, batteries, lubricants. It is used
for every practical example. Always labelled as an **example**, never presented as ERPNext
documentation. Amounts are in PKR (`Rs.`).
