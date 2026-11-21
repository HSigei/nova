/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: "#0B0E13",
        panel: "#10151D",
        elevated: "#151B25",
        border: "#252D39",
        muted: "#8995A5",
        accent: "#20D9F2",
        violet: "#9575FF",
        ok: "#36C98F",
        warn: "#E9B65A",
        danger: "#F07178",
        foreground: "#e6edf3",
      },
      fontFamily: {
        mono: ["JetBrains Mono", "Consolas", "monospace"],
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};