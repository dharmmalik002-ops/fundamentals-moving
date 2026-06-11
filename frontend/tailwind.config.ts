import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Premium terminal palette: deep charcoal, not pure black
        ink: {
          950: "#0c0e12",
          900: "#11141a",
          850: "#161a22",
          800: "#1c212b",
          700: "#272e3b",
          600: "#394355",
          400: "#6b7689",
          300: "#8b96a8",
          200: "#b4bdcc",
          100: "#dde2eb",
        },
        accent: {
          DEFAULT: "#10b981", // emerald
          dim: "#0d9268",
          glow: "#34d399",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      animation: {
        "fade-in": "fadeIn 0.3s ease-out",
        shimmer: "shimmer 1.6s infinite linear",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0", transform: "translateY(4px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-400px 0" },
          "100%": { backgroundPosition: "400px 0" },
        },
      },
    },
  },
  plugins: [],
};
export default config;
