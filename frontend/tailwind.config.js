/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "system-ui", "-apple-system", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      colors: {
        silver: {
          50: "#F8F9FC",
          100: "#F0F2F7",
          200: "#E3E6EE",
          300: "#CDD2DF",
          400: "#9FA6B8",
          500: "#737A8D",
          600: "#545A6B",
          700: "#3C404D",
          800: "#242731",
          900: "#161820",
          950: "#0E1016",
        },
        iris: {
          50: "#F5F3FC",
          100: "#EAE6F7",
          200: "#D6CEF0",
          300: "#B8A8E4",
          400: "#9580D2",
          500: "#745DBB",
          600: "#5E47A3",
          700: "#4A3684",
        },
      },
      boxShadow: {
        glass: "0 8px 32px rgba(22, 24, 32, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.85)",
        "glass-dark": "0 12px 36px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.07)",
        chrome: "0 14px 40px -12px rgba(74, 54, 132, 0.14), 0 4px 12px rgba(22, 24, 32, 0.05)",
      },
    },
  },
  plugins: [],
};
