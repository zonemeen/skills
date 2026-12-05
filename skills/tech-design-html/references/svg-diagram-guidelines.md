# Vector SVG Technical Diagram Design Guidelines

Standards for generating palette-consistent, overlap-free `.svg` technical diagrams via Python scripts for lossless inline embedding into single-file HTML specifications.

---

## 1. Unified Design System (Palette & Typography)

- **Cross-Platform Font Stacks (CJK + Latin safe)**:
  - Prose / Labels: `font-family="PingFang SC, Hiragino Sans GB, Microsoft YaHei, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"`
  - Code / Identifiers: `font-family="JetBrains Mono, Menlo, Monaco, Consolas, monospace"`
- **Semantic Color Palette (crisp on light backgrounds & print)**:
  - Primary Title / Core Service (Deep Navy): `#1E3A5F` (accent `#2B6CB0`, tint `#EBF4FF`, border `#90CDF4`)
  - Ingress / External Callers (Amber): `#B7791F` (tint `#FFFBEB`, border `#F6E05E`)
  - Data Persistence / Config Store (Teal): `#0D7377` (tint `#E6FFFA`, border `#81E6D9`)
  - Third-Party Dependencies / Compute Runtime (Indigo): `#553C9A` (tint `#FAF5FF`, border `#D6BCFA`)
  - Success / Async Jobs / Ready State (Forest Green): `#276749` (tint `#F0FFF4`, border `#9AE6B4`)
  - Error / Termination / Security Deny (Brick Red): `#9B2C2C` (tint `#FFF5F5`, border `#FEB2B2`)
  - Body Text `#2D3748`, Muted Caption `#4A5568`, Neutral Surface `#F7FAFC`, Divider `#CBD5E0`.

---

## 2. Canvas Sizing & Responsiveness

- **Always set explicit `viewBox="0 0 W H"`**: recommended logical width `960–1240`, height sized organically with `>= 24px` bottom margin.
- The HTML wrapper applies `svg { max-width: 100%; height: auto; }`—never rely on overflowing fixed pixel layouts.
- Place a white rounded backdrop `<rect width="W" height="H" fill="#FFFFFF" rx="8"/>` at the root of every SVG so diagrams stay high-contrast even when the reader switches the HTML page to dark mode.

---

## 3. Six Layout & Anti-Overlap Guardrails

1. **Glyph Width Estimation**: Estimate CJK characters as `font_size * 1.05` and ASCII characters as `font_size * 0.6`. Ensure every card width is `>= max_line_width + 28px`.
2. **E-R Column Clearance**: Maintain at least `20px` clear horizontal gutter between left badge+field names (`PK`/`UK`/`FK`) and right-aligned data types; keep wide E-R cards `>= 230px`.
3. **White Mask Behind Arrow Labels**: Whenever an arrow label crosses dashed lifelines or connectors, place a borderless `<rect fill="#FFFFFF"/>` directly behind the text so lines never strike through letters.
4. **Group Header Safe Offset**: Reserve at least `32px` at the top of any group container for its title; place child cards starting at `group_y + 34` so connectors never collide with section headers.
5. **Clean Arrowhead Landing**: Use `refX="9"` on arrow markers and stop line endpoints `2px` outside target card borders so arrowheads never poke into inner text.
6. **Mandatory Visual QA**: For complex diagrams (> 8 nodes: system architecture, deployment topology, E-R), render to temporary PNGs via `rsvg-convert` (if installed) and visually inspect with `read_file` to confirm zero overlaps or clipping before final HTML compilation.
