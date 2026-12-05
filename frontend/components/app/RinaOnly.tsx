'use client';
import * as React from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Users } from 'lucide-react';
import { Button } from '@/components/creditlens/core';
import { EmptyState } from '@/components/creditlens/feedback';

export function RinaOnlyEmpty() {
  const router = useRouter();
  return (
    <EmptyState icon={Users} title="Full demo data is seeded for Rina only"
      action={<Button variant="filled" onClick={() => router.push('/officer/borrowers/rina')}>Open Rina’s profile</Button>}>
      This borrower is listed so the portfolio looks realistic. Rina’s profile has the whole flow.
    </EmptyState>
  );
}

/** Renders children for Rina, the shared empty state for every other borrower. */
export function RinaGate({ children }: { children: React.ReactNode }) {
  const { id } = useParams<{ id: string }>();
  return id === 'rina' ? <>{children}</> : <RinaOnlyEmpty />;
}
