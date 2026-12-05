import { OfficerShell } from '@/components/app/OfficerShell';

export default function OfficerLayout({ children }: { children: React.ReactNode }) {
  return <OfficerShell>{children}</OfficerShell>;
}
