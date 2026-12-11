'use client';
import { useQuery } from '@tanstack/react-query';
import { dataSource } from './source';

export const useBorrowers = () => useQuery({ queryKey: ['borrowers'], queryFn: () => dataSource.listBorrowers() });
export const useBorrower = (id: string) => useQuery({ queryKey: ['borrowers', id], queryFn: () => dataSource.getBorrower(id) });
