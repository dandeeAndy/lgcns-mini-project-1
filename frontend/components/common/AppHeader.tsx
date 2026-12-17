import Link from "next/link";
import { Brand } from "./Brand";
import styles from "./appHeader.module.css";

type Props = {
  nickname: string;
  pathname: string;
  onLogout: () => void;
  loggingOut: boolean;
  error: string;
  onNewChat?: () => void;
  newChatDisabled?: boolean;
};

export function AppHeader({ nickname, pathname, onLogout, loggingOut, error, onNewChat, newChatDisabled }: Props) {
  const active = pathname === "/tils/new" ? "new" : pathname === "/chat" ? "chat" : "tils";

  return <>
    <header className={styles.header}>
      <Brand href="/tils" />
      <nav className={styles.nav} aria-label="주 메뉴">
        <Link href="/tils" aria-current={active === "tils" ? "page" : undefined}>내 TIL</Link>
        <Link href="/tils/new" aria-current={active === "new" ? "page" : undefined}>새 TIL 쓰기</Link>
        <Link href="/chat" aria-current={active === "chat" ? "page" : undefined}
          title={onNewChat ? "새 대화 시작" : undefined}
          onNavigate={onNewChat && (event => {
            event.preventDefault();
            if (!newChatDisabled) onNewChat();
          })}>학습 튜터</Link>
      </nav>
      <details className={styles.account}>
        <summary aria-label={nickname + " 계정 메뉴"}>{nickname}</summary>
        <div className={styles.accountMenu}>
          {onNewChat && <button type="button" disabled={newChatDisabled} onClick={event => {
            onNewChat();
            event.currentTarget.closest("details")?.removeAttribute("open");
          }}>새 대화</button>}
          <button type="button" disabled={loggingOut} onClick={onLogout}>로그아웃</button>
        </div>
      </details>
    </header>
    {error && <p className={styles.alert} role="alert">{error}</p>}
  </>;
}
