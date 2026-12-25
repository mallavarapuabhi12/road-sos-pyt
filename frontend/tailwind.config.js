/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        amberbrand: {
          50: '#FFF9E6',
          100: '#FDF0C4',
          200: '#FAE08B',
          300: '#F6CF5E',
          400: '#F2BF42',
          500: '#E5AA20',
          600: '#C48A10',
        },
        charcoal: {
          900: '#111114',
          800: '#1B1C20',
          700: '#2A2C32',
          600: '#4B4E57',
        },
        canvas: '#F6F6F8',
        sos: {
          50: '#FEF2F2',
          500: '#EF4444',
          600: '#DC2626',
          700: '#B91C1C',
        },
        navy: '#0F1E3A',
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', '"Inter"', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        soft: '0 8px 30px rgba(17, 17, 20, 0.06)',
        card: '0 4px 20px rgba(17, 17, 20, 0.05)',
        pill: '0 14px 36px rgba(17, 17, 20, 0.24)',
        sos: '0 10px 28px rgba(220, 38, 38, 0.34)',
      },
      borderRadius: {
        '4xl': '2rem',
      },
    },
  },
  plugins: [],
};
