"use client";

import Link from "next/link";
import { Logo, NavItem } from "./Navigation";
import styles from "./appHeader.module.css";

export type AppHeaderProps = {
  nickname: string;
<<<<<<< HEAD
  active: "tils" | "write" | "chat";
=======
  /** 'mypage'는 메뉴 탭이 없어서 아무 탭도 강조하지 않는다 */
  active: "tils" | "write" | "chat" | "mypage";
  /** @deprecated 로그아웃은 마이페이지로 옮겨서 헤더에서 쓰지 않는다. 부르는 쪽 정리 후 지운다 */
  onLogout?: () => void;
  /** @deprecated onLogout과 함께 지운다 */
  loggingOut?: boolean;
  error?: string;
>>>>>>> 410cfd92e66cc3fa081f8fad034189a558c64538
  onNewChat?: () => void;
  newChatDisabled?: boolean;
};

const navigation = [
  { key: "tils", href: "/tils", label: "내 TIL" },
  { key: "write", href: "/tils/new", label: "새 TIL 쓰기" },
  { key: "chat", href: "/chat", label: "학습 튜터" },
] as const;

<<<<<<< HEAD
export function AppHeader({ nickname, active, onNewChat, newChatDisabled }: AppHeaderProps) {
  return (
=======
export function AppHeader({ nickname, active, error, onNewChat, newChatDisabled }: AppHeaderProps) {
  const label = nickname + " 님";
  const mypage = active === "mypage";
  return <>
>>>>>>> 410cfd92e66cc3fa081f8fad034189a558c64538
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
      {onNewChat ? <details className={styles.account} onBlur={event => {
        if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
      }} onKeyDown={event => {
        if (event.key === "Escape") {
          event.currentTarget.open = false;
          event.currentTarget.querySelector("summary")?.focus();
        }
      }}>
        <summary aria-label={label + " 계정 메뉴"}>{label}</summary>
        <div className={styles.accountMenu}>
          <button type="button" disabled={newChatDisabled} onClick={event => {
            event.currentTarget.closest("details")?.removeAttribute("open");
            onNewChat();
          }}>새 대화</button>
<<<<<<< HEAD
=======
          <Link href="/mypage">마이페이지</Link>
>>>>>>> 410cfd92e66cc3fa081f8fad034189a558c64538
        </div>
      </details> : <Link href="/mypage" className={styles.account} aria-current={mypage ? "page" : undefined}
        title="마이페이지">{label}</Link>}
    </header>
  );
}
