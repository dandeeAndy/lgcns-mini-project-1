import Link from 'next/link';
import type { ReactNode } from 'react';
import styles from './styles/navigation.module.css';

export function Logo({ href = '/' }: { href?: string }) {
  return <Link href={href} className={styles.logo}>
    <span className={styles.mark} aria-hidden />TIL 학습 도우미
  </Link>;
}

export function AuthHeader({ href }: { href?: string }) {
  return <header className={styles.header}><Logo href={href} /></header>;
}

export function NavItem({ href, active, children }: {
  href: string; active?: boolean; children: ReactNode;
}) {
  return <Link href={href} aria-current={active ? 'page' : undefined}
    className={active ? styles.navItem + ' ' + styles.active : styles.navItem}>
    {children}
  </Link>;
}
