import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

const globalsCssPath = path.resolve(process.cwd(), "src/styles/globals.css");
const css = readFileSync(globalsCssPath, "utf8");

describe("globals.css accessibility tokens and rules", () => {
  it("defines accessible border-control and focus-ring tokens while keeping decorative --border", () => {
    expect(css).toContain("--border: #cfd6c9;");
    expect(css).toContain("--border-control: #6f7a70;");
    expect(css).toContain("--focus-ring: #214a34;");
  });

  it("uses --border-control for secondary buttons and form controls", () => {
    expect(css).toMatch(/\.secondary-button\s*\{[^}]*border:\s*1px solid var\(--border-control\);/s);
    expect(css).toMatch(
      /\.event-create__field input,\s*\.event-create__field select,\s*\.event-create__field textarea\s*\{[^}]*border:\s*1px solid var\(--border-control\);/s,
    );
  });

  it("renders underlines on .detail-link by default and enhances hover and focus-visible states", () => {
    expect(css).toMatch(
      /\.detail-link\s*\{[^}]*text-decoration:\s*underline;[^}]*text-underline-offset:\s*0\.18em;[^}]*text-decoration-thickness:\s*1\.5px;/s,
    );
    expect(css).toMatch(
      /\.detail-link:hover,\s*\.detail-link:focus-visible\s*\{[^}]*color:\s*var\(--text\);[^}]*text-decoration-thickness:\s*2\.5px;/s,
    );
  });

  it("defines a shared focus-visible indicator and forced-colors fallback without removing outlines", () => {
    expect(css).toMatch(
      /a:focus-visible,\s*button:focus-visible,\s*input:focus-visible,\s*select:focus-visible,\s*textarea:focus-visible,\s*\[tabindex\]:not\(\[tabindex="-1"\]\):focus-visible\s*\{[^}]*outline:\s*2px solid var\(--focus-ring\);[^}]*outline-offset:\s*2px;/s,
    );
    expect(css).toMatch(
      /@media\s*\(forced-colors:\s*active\)\s*\{[^}]*outline:\s*2px solid CanvasText;/s,
    );
    expect(css).not.toMatch(/outline:\s*(none|0)\b/i);
  });
});
