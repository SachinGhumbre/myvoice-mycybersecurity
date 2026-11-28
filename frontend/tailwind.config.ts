import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          900: "#0B1F3A",
          800: "#122B4F",
          700: "#1A3D6E",
        },
      },
    },
  },
  plugins: [],
};
export default config;
