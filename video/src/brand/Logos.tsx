import type { CSSProperties } from "react";
import { Img, staticFile } from "remotion";

/**
 * Brand marks. Both components render the original files untouched:
 * no recolouring, filters, cropping, outlines or merged lockups.
 *
 * Usage rules (docs/VIDEO_STYLE_GUIDE.md § Brand usage):
 *  - WebPenter = producer identity (ident, credit, end card, corner bug).
 *  - ERPNext logo = identifies the SUBJECT of the course only. Never placed
 *    inside a WebPenter lockup, never as our own branding, never implying
 *    endorsement by Frappe.
 *  - Keep clear space of at least 25% of the mark's size around each logo,
 *    and never show the two marks touching or framed together as one unit.
 */

type LogoProps = { size: number; style?: CSSProperties };

export const WEBPENTER_LOGO = "brand/webpenter-logo.webp";
export const ERPNEXT_LOGO = "brand/erpnext-logo.svg";

export const WebPenterLogo: React.FC<LogoProps> = ({ size, style }) => (
  <Img
    src={staticFile(WEBPENTER_LOGO)}
    alt="WebPenter"
    style={{
      width: size,
      height: size,
      // The source artwork is a square tile; a small radius matches our UI cards.
      borderRadius: size * 0.18,
      display: "block",
      ...style,
    }}
  />
);

export const ErpNextLogo: React.FC<LogoProps> = ({ size, style }) => (
  <Img
    src={staticFile(ERPNEXT_LOGO)}
    alt="ERPNext"
    style={{ width: size, height: size, display: "block", ...style }}
  />
);
