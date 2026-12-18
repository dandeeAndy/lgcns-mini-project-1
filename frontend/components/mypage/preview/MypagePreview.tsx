'use client';

import type { ReactNode } from 'react';
import { MypageProvider } from '../MypageProvider';
import { previewGateway } from './previewGateway';

export function MypagePreview({ children }: { children: ReactNode }) {
  return <MypageProvider api={previewGateway}
    onLogout={() => window.alert('개발 미리보기에서는 실제 로그인·로그아웃을 하지 않습니다.')}>
    {children}
  </MypageProvider>;
}
