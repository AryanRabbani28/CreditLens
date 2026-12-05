import { Banner } from '@/components/creditlens/feedback';
import { borrowers } from '@/components/creditlens/fixtures';

export function generateStaticParams() {
  return borrowers.map((b) => ({ id: b.id }));
}

export default async function BorrowerLayout({ children, params }: { children: React.ReactNode; params: Promise<{ id: string }> }) {
  const { id } = await params;
  const b = borrowers.find((x) => x.id === id);
  return (
    <>
      {b?.status === 'stale' && (
        <Banner tone="warning" title={`Records last updated ${b.daysSinceUpdate} days ago. Stale records cannot support a current health assessment.`} />
      )}
      {children}
    </>
  );
}
