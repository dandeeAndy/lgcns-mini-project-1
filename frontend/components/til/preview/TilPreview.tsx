'use client';

import type { ReactNode } from 'react';
import { TilProvider } from '../TilProvider';
import { previewGateway } from './previewGateway';

export function TilPreview({ children }: { children: ReactNode }) {
  return <TilProvider api={previewGateway} nickname="열공러" onLogout={() => window.alert('개발 미리보기에서는 실제 로그인·로그아웃을 하지 않습니다.')}>
    {children}
  </TilProvider>;
}
