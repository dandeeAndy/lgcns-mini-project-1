import type { ReactNode } from 'react';
import { TilShell } from '../../components/til/TilShell';

export default function Layout({ children }: { children: ReactNode }) {
  return <TilShell>{children}</TilShell>;
}
