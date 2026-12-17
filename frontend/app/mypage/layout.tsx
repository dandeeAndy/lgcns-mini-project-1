import type { ReactNode } from 'react';
import { MypageShell } from '../../components/mypage/MypageShell';

export default function Layout({ children }: { children: ReactNode }) {
  return <MypageShell>{children}</MypageShell>;
}
