/** Hex accent colors for the small set of chart/badge spots that need a
 *  literal color value (SVG stroke, recharts fill, inline style) rather
 *  than a Tailwind class, so they still swap between light and dark. */
export interface AccentPalette {
  cyan: string;
  cyan2: string;
  violet: string;
  amber: string;
  green: string;
  red: string;
}

const dark: AccentPalette = {
  cyan: "#22d3ee",
  cyan2: "#38e1ff",
  violet: "#a78bfa",
  amber: "#f59e0b",
  green: "#22c55e",
  red: "#ef4444",
};

const light: AccentPalette = {
  cyan: "#0e7490",
  cyan2: "#0891b2",
  violet: "#7c3aed",
  amber: "#b45309",
  green: "#16a34a",
  red: "#dc2626",
};

export function accentPalette(theme: "light" | "dark"): AccentPalette {
  return theme === "dark" ? dark : light;
}

export function verdictColor(theme: "light" | "dark", verdict: string | null | undefined): string {
  const p = accentPalette(theme);
  const map: Record<string, string> = { real: p.green, fake: p.red, uncertain: p.amber };
  return map[verdict ?? "uncertain"] ?? p.amber;
}
