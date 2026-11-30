/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        linen: "#FAF8F5",
        parchment: "#F3EFE8",
        ink: "#1E1C1A",
        muted: "#6E6860",
        hairline: "#E8E1D6",
        terracotta: "#B85D3B",
        "terracotta-dark": "#9E4B2D",
        sage: "#5F7464",
      },
      fontFamily: {
        serif: ['"Iowan Old Style"', '"New York"', "Georgia", "Cambria", "serif"],
        sans: ["-apple-system", "BlinkMacSystemFont", '"SF Pro Text"', '"Segoe UI"', "Roboto", "sans-serif"],
      },
      boxShadow: {
        studio: "0 14px 40px -16px rgba(30, 28, 26, 0.10), 0 2px 8px -2px rgba(30, 28, 26, 0.05)",
        card: "0 6px 20px -10px rgba(30, 28, 26, 0.08)",
      },
    },
  },
  plugins: [],
};
