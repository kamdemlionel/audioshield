import colors from "tailwindcss/colors";

/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Chakra Petch"', "ui-sans-serif", "system-ui"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      colors: {
        ink: "rgb(var(--color-ink) / <alpha-value>)",
        panel: "rgb(var(--color-panel) / <alpha-value>)",
        fg: "rgb(var(--color-fg) / <alpha-value>)",
        cyber: {
          200: "rgb(var(--color-cyber-200) / <alpha-value>)",
          300: "rgb(var(--color-cyber-300) / <alpha-value>)",
          400: "rgb(var(--color-cyber-400) / <alpha-value>)",
          500: "rgb(var(--color-cyber-500) / <alpha-value>)",
          600: "rgb(var(--color-cyber-600) / <alpha-value>)",
        },
        signal: {
          real: "rgb(var(--color-signal-real) / <alpha-value>)",
          fake: "rgb(var(--color-signal-fake) / <alpha-value>)",
          warn: "rgb(var(--color-signal-warn) / <alpha-value>)",
        },
        // Muted body copy uses the stock slate scale everywhere in the app;
        // override just the shades we use so light/dark can repoint them.
        slate: {
          ...colors.slate,
          200: "rgb(var(--color-slate-200) / <alpha-value>)",
          300: "rgb(var(--color-slate-300) / <alpha-value>)",
          400: "rgb(var(--color-slate-400) / <alpha-value>)",
          500: "rgb(var(--color-slate-500) / <alpha-value>)",
          600: "rgb(var(--color-slate-600) / <alpha-value>)",
        },
      },
      boxShadow: { glow: "0 0 40px -8px rgba(34,211,238,0.45)" },
    },
  },
  plugins: [],
};
