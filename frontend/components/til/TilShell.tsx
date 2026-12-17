'use client';

import { usePathname } from 'next/navigation';
import type { ReactNode } from 'react';
import { AppLayout } from '../common/AppLayout';
import { useTilIntegration } from './TilProvider';
import styles from './til.module.css';

import { TilPreview } from './preview/TilPreview';

export function TilShell({ children }: { children: ReactNode }) {
  const integration = useTilIntegration();
  const pathname = usePathname();
  if (!integration && process.env.NODE_ENV === 'development') {
    return <TilPreview><TilShell>{children}</TilShell></TilPreview>;
  }
  if (!integration) return <AppLayout active="tils" nickname="연결 대기" onLogout={() => {}}><section className={styles.state} role="status"><h1>TIL 화면 연결 준비</h1><p>잠시만 기다려 주세요</p></section></AppLayout>;
  return <AppLayout active={pathname.endsWith('/new') || pathname.endsWith('/edit') ? 'write' : 'tils'} nickname={integration.nickname} onLogout={integration.onLogout}>{children}</AppLayout>;
}
