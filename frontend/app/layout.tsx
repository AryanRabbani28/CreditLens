import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './tokens.css';
import './creditlens.css';
import './app.css';
import { Providers } from '@/components/app/Providers';
import { Tour } from '@/components/app/Tour';

const inter = Inter({ subsets: ['latin'], axes: ['opsz'], variable: '--font-inter', display: 'swap' });

export const metadata: Metadata = {
  title: 'CreditLens · static mockup',
  description: 'Size the loan to the cash flow. Static mockup with synthetic data.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="dark" className={inter.variable}>
      <body>
        <Providers>
          {children}
          <Tour />
        </Providers>
      </body>
    </html>
  );
}
