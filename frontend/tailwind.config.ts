import type { Config } from 'tailwindcss';

const config: Config = {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        apix: {
          bg: '#F7F9FC',
          navy: '#101B35',
          navyLight: '#1A294B',
          blue: '#2563EB',
          cyan: '#06B6D4',
          success: '#16A34A',
          warning: '#F59E0B',
          danger: '#DC2626',
        },
      },
      fontFamily: {
        sans: [
          'Plus Jakarta Sans',
          'Inter',
          '-apple-system',
          'BlinkMacSystemFont',
          'Segoe UI',
          'Roboto',
          'sans-serif',
        ],
        mono: ['JetBrains Mono', 'Fira Code', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(16, 27, 53, 0.05), 0 10px 30px -12px rgba(16, 27, 53, 0.08)',
        elevated: '0 12px 40px -12px rgba(16, 27, 53, 0.16)',
      },
    },
  },
  plugins: [],
};

export default config;

