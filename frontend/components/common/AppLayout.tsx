'use client';

import Link from 'next/link';
import type { ReactNode } from 'react';
import styles from './ui.module.css';

export function AppLayout({ active, nickname, onLogout, children }: {
  active: 'tils' | 'write' | 'chat'; nickname: string;
  onLogout: () => void; children: ReactNode;
}) {
  return <div className={styles.app}>
    <a className={styles.skip} href="#main-content">본문으로 이동</a>
    <header className={styles.header}>
      <div className={styles.left}>
        <Link href="/tils" className={styles.logo}><span className={styles.mark} aria-hidden />TIL 학습 도우미</Link>
        <nav aria-label="주 메뉴" className={styles.nav}>
          {([{key:'tils',href:'/tils',label:'내 TIL'}, {key:'write',href:'/tils/new',label:'새 TIL 쓰기'}, {key:'chat',href:'/chat',label:'학습 튜터'}] as const).map(item =>
            <Link key={item.key} href={item.href} className={active === item.key ? styles.active : ''} aria-current={active === item.key ? 'page' : undefined}>{item.label}</Link>)}
        </nav>
      </div>
      <div className={styles.account}><span>{nickname}</span><span aria-hidden>·</span><button type="button" onClick={onLogout}>로그아웃</button></div>
    </header>
    <main id="main-content" className={styles.main}><div className={styles.surface}>{children}</div></main>
  </div>;
}
