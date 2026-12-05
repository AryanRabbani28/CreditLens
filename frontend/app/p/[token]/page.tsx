import type { Metadata } from 'next';
import { PublicPassport } from '@/components/app/PublicPassport';

export const metadata: Metadata = { title: 'CreditLens Financial Passport', robots: { index: false, follow: false } };

export function generateStaticParams() {
  return [{ token: 'k7Qm2xLp' }];
}

export default function Page() {
  return <PublicPassport />;
}
