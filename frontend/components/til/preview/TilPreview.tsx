'use client';

import type { ReactNode } from 'react';
import { TilProvider } from '../TilProvider';
import { previewGateway } from './previewGateway';

export function TilPreview({ children }: { children: ReactNode }) {
  return <TilProvider api={previewGateway} nickname="열공러" onLogout={() => window.alert('개발 미리보기에서는 실제 로그인·로그아웃을 하지 않습니다.')}>
    <aside style={{ padding:'6px 20px', fontSize:12, color:'#566080', background:'#eef0fa' }}>개발 미리보기 · 예시 데이터입니다. 변경 내용은 새로고침하면 초기화됩니다.</aside>
    {children}
  </TilProvider>;
}
