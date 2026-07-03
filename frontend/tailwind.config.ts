import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#1d2632",
        line: "#d9e1ea",
        mist: "#eef4f8",
        sage: "#6f8878",
        clay: "#b7664b",
      },
      boxShadow: {
        panel: "0 18px 45px rgba(29, 38, 50, 0.12)",
      },
    },
  },
  plugins: [],
};

export default config;
