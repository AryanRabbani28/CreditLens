import type { Metadata } from 'next';
import { PublicPassport } from '@/components/app/PublicPassport';

export const metadata: Metadata = {
  title: 'CreditLens Financial Passport',
  robots: { index: false, follow: false },
  referrer: 'no-referrer',
};

// The link is /p/#<token>: a static page (the site is a static export) and a fragment the browser never sends to
// any server, so the token stays out of host logs and Referer headers.
export default function Page() {
  return <PublicPassport />;
}
