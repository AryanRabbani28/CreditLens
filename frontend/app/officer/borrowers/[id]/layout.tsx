import { mockSource } from '@/lib/data/mock';

// ponytail: static export only builds pages for borrower ids known at build time; borrowers created later get no page until the static export is dropped (needed by Day 17 for /p/[token]).
export async function generateStaticParams() {
  return (await mockSource.listBorrowers()).map((b) => ({ id: b.id }));
}

export default function BorrowerLayout({ children }: { children: React.ReactNode }) {
  return children;
}
