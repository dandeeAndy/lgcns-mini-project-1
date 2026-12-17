'use client';

import Link from 'next/link';
import styles from './ui.module.css';

export interface AppHeaderProps {
  active: 'tils' | 'write' | 'chat';
  nickname: string;
  onLogout?: () => void;
}

const navigation = [
  { key: 'tils', href: '/tils', label: '내 TIL' },
  { key: 'write', href: '/tils/new', label: '새 TIL 쓰기' },
  { key: 'chat', href: '/chat', label: '학습 튜터' },
] as const;

export function AppHeader({ active, nickname, onLogout }: AppHeaderProps) {
  return <header className={styles.header}>
    <div className={styles.left}>
      <Link href="/tils" className={styles.logo}>
        <span className={styles.mark} aria-hidden />TIL 학습 도우미
      </Link>
      <nav aria-label="주 메뉴" className={styles.nav}>
        {navigation.map(item => <Link key={item.key} href={item.href}
          className={active === item.key ? styles.active : ''}
          aria-current={active === item.key ? 'page' : undefined}>{item.label}</Link>)}
      </nav>
    </div>
    {onLogout ? (
      <details className={styles.account}
        onBlur={event => {
          if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
        }}
        onKeyDown={event => {
          if (event.key === 'Escape') {
            event.currentTarget.open = false;
            event.currentTarget.querySelector('summary')?.focus();
          }
        }}>
        <summary aria-label={nickname + ' 계정 메뉴'}>{nickname}</summary>
        <button type="button" onClick={event => {
          event.currentTarget.closest('details')?.removeAttribute('open');
          onLogout();
        }}>로그아웃</button>
      </details>
    ) : <span className={styles.account}>{nickname}</span>}
  </header>;
}
