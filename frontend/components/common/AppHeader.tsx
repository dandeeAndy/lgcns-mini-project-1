import Link from "next/link";
import { Brand } from "./Brand";
import styles from "./appHeader.module.css";

<<<<<<< HEAD
export type AppHeaderProps = {
=======
import { Logo, NavItem } from './Navigation';
import styles from './styles/navigation.module.css';

export interface AppHeaderProps {
  active: 'tils' | 'write' | 'chat';
>>>>>>> 41875b691e844d498fd64dd8468f992d9f794491
  nickname: string;
  active: "tils" | "write" | "chat";
  onLogout?: () => void;
  loggingOut?: boolean;
  error?: string;
  onNewChat?: () => void;
  newChatDisabled?: boolean;
};

<<<<<<< HEAD
export function AppHeader({ nickname, active, onLogout, loggingOut, error, onNewChat, newChatDisabled }: AppHeaderProps) {
  return <>
    <header className={styles.header}>
      <Brand href="/tils" />
      <nav className={styles.nav} aria-label="주 메뉴">
        <Link href="/tils" aria-current={active === "tils" ? "page" : undefined}>내 TIL</Link>
        <Link href="/tils/new" aria-current={active === "write" ? "page" : undefined}>새 TIL 쓰기</Link>
        <Link href="/chat" aria-current={active === "chat" ? "page" : undefined}
          title={onNewChat ? "새 대화 시작" : undefined}
          onNavigate={onNewChat && (event => {
            event.preventDefault();
            if (!newChatDisabled) onNewChat();
          })}>학습 튜터</Link>
=======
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
>>>>>>> 41875b691e844d498fd64dd8468f992d9f794491
      </nav>
      {onLogout ? <details className={styles.account} onBlur={event => {
        if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
      }} onKeyDown={event => {
        if (event.key === "Escape") {
          event.currentTarget.open = false;
          event.currentTarget.querySelector("summary")?.focus();
        }
      }}>
        <summary aria-label={nickname + " 계정 메뉴"}>{nickname}</summary>
        <div className={styles.accountMenu}>
          {onNewChat && <button type="button" disabled={newChatDisabled} onClick={event => {
            onNewChat();
            event.currentTarget.closest("details")?.removeAttribute("open");
          }}>새 대화</button>}
          <button type="button" disabled={loggingOut} onClick={onLogout}>로그아웃</button>
        </div>
      </details> : <span className={styles.account}>{nickname}</span>}
    </header>
    {error && <p className={styles.alert} role="alert">{error}</p>}
  </>;
}
