/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070b12",
          900: "#0c1220",
          850: "#0f1629",
          800: "#141d32",
          700: "#1a2640",
        },
      },
      boxShadow: {
        glow: "0 0 24px rgba(59, 130, 246, 0.15)",
      },
    },
  },
  plugins: [],
};
