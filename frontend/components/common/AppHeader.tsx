"use client";

import { Logo, NavItem } from "./Navigation";
import styles from "./appHeader.module.css";

export type AppHeaderProps = {
  nickname: string;
  active: "tils" | "write" | "chat";
  onLogout?: () => void;
  loggingOut?: boolean;
  error?: string;
  onNewChat?: () => void;
  newChatDisabled?: boolean;
};

const navigation = [
  { key: "tils", href: "/tils", label: "내 TIL" },
  { key: "write", href: "/tils/new", label: "새 TIL 쓰기" },
  { key: "chat", href: "/chat", label: "학습 튜터" },
] as const;

export function AppHeader({ nickname, active, onLogout, loggingOut, error, onNewChat, newChatDisabled }: AppHeaderProps) {
  return <>
    <header className={styles.header}>
      <Logo href="/tils" />
      <nav className={styles.nav} aria-label="주 메뉴">
        {navigation.map(item => <NavItem
          key={item.key}
          href={item.href}
          active={active === item.key}
          title={item.key === "chat" && onNewChat ? "새 대화 시작" : undefined}
          onNavigate={item.key === "chat" && onNewChat ? event => {
            event.preventDefault();
            if (!newChatDisabled) onNewChat();
          } : undefined}
        >{item.label}</NavItem>)}
      </nav>
      {onLogout || onNewChat ? <details className={styles.account} onBlur={event => {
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
            event.currentTarget.closest("details")?.removeAttribute("open");
            onNewChat();
          }}>새 대화</button>}
          {onLogout && <button type="button" disabled={loggingOut} onClick={event => {
            event.currentTarget.closest("details")?.removeAttribute("open");
            onLogout();
          }}>로그아웃</button>}
        </div>
      </details> : <span className={styles.account}>{nickname}</span>}
    </header>
    {error && <p className={styles.alert} role="alert">{error}</p>}
  </>;
}
