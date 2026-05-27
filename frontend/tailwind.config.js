/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        court: '#1a1a2e',
        accent: '#ff6b00',
        card: '#16213e',
        border: '#0f3460',
      },
    },
  },
  plugins: [],
}
