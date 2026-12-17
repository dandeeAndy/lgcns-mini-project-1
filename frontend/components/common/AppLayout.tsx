'use client';

import type { ReactNode } from 'react';
import { AppHeader, type AppHeaderProps } from './AppHeader';
import styles from './styles/navigation.module.css';

export function AppLayout({ children, ...headerProps }: AppHeaderProps & { children: ReactNode }) {
  return <div className={styles.app}>
    <a className={styles.skip} href="#main-content">본문으로 이동</a>
    <AppHeader {...headerProps} />
    <main id="main-content" className={styles.main}><div className={styles.surface}>{children}</div></main>
  </div>;
}
