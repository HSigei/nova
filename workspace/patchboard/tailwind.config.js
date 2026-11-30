/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        charcoal: {
          900: '#0a0a0c',
          800: '#121216',
          700: '#1a1a20',
          600: '#25252e',
          500: '#32323f',
        },
        linear: {
          border: '#272730',
          hover: '#1e1e26',
          active: '#2b2b36',
          text: '#ededef',
          muted: '#9ba1a6',
        }
      }
    },
  },
  plugins: [],
};
