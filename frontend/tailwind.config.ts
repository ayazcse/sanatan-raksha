import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Deep midnight navy — the night sky behind a lit gopuram.
        navy: {
          50: "#EEF1F6",
          100: "#D6DCE8",
          300: "#8C9AB8",
          500: "#3D4A6B",
          700: "#1C2333",
          800: "#161C29",
          900: "#0F131D",
        },
        // Warm ivory — aged palm-leaf manuscript paper, not clinical cream.
        ivory: {
          DEFAULT: "#FBF6EC",
          100: "#FFFDF9",
          200: "#F6EFDD",
          300: "#EEE3C9",
        },
        // Marigold saffron — the devotional accent.
        saffron: {
          50: "#FDF0E1",
          200: "#F3C488",
          400: "#EC9B48",
          500: "#E27E1F",
          600: "#C6680F",
          700: "#9C520C",
        },
        // Antique brass/gold — temple fittings, never a shiny web-gold.
        brass: {
          200: "#E7D4A1",
          400: "#C7A355",
          500: "#B8923F",
          700: "#8A6B2A",
        },
        // Oxidised copper-green — restrained support colour.
        verdigris: {
          400: "#6E8E80",
          500: "#54705F",
          700: "#3C5146",
        },
        stone: {
          200: "#E5DAC3",
          300: "#D6C6A3",
          400: "#CBB998",
        },
      },
      fontFamily: {
        // Martel: designed for Indian-script typesetting, inscriptional
        // slab-serif weight — carries the brand's heritage identity.
        display: ["var(--font-martel)", "Georgia", "serif"],
        // Hind: pairs with Martel, built for the same script family.
        body: ["var(--font-hind)", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      maxWidth: {
        prose: "68ch",
      },
      backgroundImage: {
        "lotus-rule":
          "repeating-linear-gradient(90deg, currentColor 0px, currentColor 3px, transparent 3px, transparent 14px)",
      },
    },
  },
  plugins: [],
};

export default config;
