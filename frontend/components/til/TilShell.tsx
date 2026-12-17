'use client';

import { usePathname } from 'next/navigation';
import type { ReactNode } from 'react';
import { AppLayout } from '../common/AppLayout';
import { useTilIntegration } from './TilProvider';
import styles from '../common/styles/til.module.css';

import { TilPreview } from './preview/TilPreview';

export function TilShell({ children }: { children: ReactNode }) {
  const integration = useTilIntegration();
  const pathname = usePathname();
  if (!integration && process.env.NODE_ENV === 'development') {
    return <TilPreview><TilShell>{children}</TilShell></TilPreview>;
  }
  const writing = pathname.endsWith('/new') || pathname.endsWith('/edit');
  return (
    <AppLayout active={writing ? 'write' : 'tils'}
      nickname={integration?.nickname ?? '연결 대기'} onLogout={integration?.onLogout}>
      {integration ? children : (
        <section className={styles.state} role="status">
          <h1>TIL 화면 연결 준비</h1>
          <p>잠시만 기다려 주세요</p>
        </section>
      )}
    </AppLayout>
  );
}
