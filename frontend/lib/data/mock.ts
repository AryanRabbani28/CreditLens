import { borrowers } from '@/components/creditlens/fixtures';
import { ApiError } from './errors';
import type { DataSource } from './source';

export const mockSource: DataSource = {
  async listBorrowers() {
    return borrowers;
  },
  async getBorrower(id) {
    const b = borrowers.find((x) => x.id === id);
    if (!b) throw new ApiError(404, 'BORROWER_NOT_FOUND', 'Borrower not found.');
    return b;
  },
};
