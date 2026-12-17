'use client';

import { Logo, NavItem } from './Navigation';
import styles from './styles/navigation.module.css';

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
      <Logo href="/tils" />
      <nav aria-label="주 메뉴" className={styles.nav}>
        {navigation.map(item => <NavItem key={item.key} href={item.href} active={active === item.key}>{item.label}</NavItem>)}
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
