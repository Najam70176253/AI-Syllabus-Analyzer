/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        light: {
          bg: "#F5F7FC",
          card: "#FFFFFF",
          primary: "#14213D",
          secondary: "#2563EB",
          accent: "#14B8A6",
        },
        dark: {
          bg: "#101B33",
          card: "#1C2B45",
          text: "#F8FAFC",
          muted: "#B7C6DF",
          accent: "#14B8A6",
        },
        brand: {
          primary: "#14213D",
          secondary: "#2563EB",
          accent: "#14B8A6",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        urdu: ["Noto Nastaliq Urdu", "Noto Naskh Arabic", "Tahoma", "sans-serif"],
      },
    },
  },
  plugins: [],
};
