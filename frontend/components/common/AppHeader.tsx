import Link from "next/link";
import { Logo, NavItem } from "./Navigation";
import styles from "./appHeader.module.css";

export type AppHeaderProps = {
  nickname: string;
  chatRoomId?: number | null;
  active: "tils" | "write" | "chat" | "mypage";
};

const navigation = [
  { key: "tils", href: "/tils", label: "내 TIL" },
  { key: "write", href: "/tils/new", label: "새 TIL 쓰기" },
  { key: "chat", href: "/chat", label: "학습 튜터" },
] as const;

export function AppHeader({ nickname, active, chatRoomId }: AppHeaderProps) {
  return (
    <header className={styles.header}>
      <Logo href="/tils" />
      <nav className={styles.nav} aria-label="주 메뉴">
        {navigation.map(item => <NavItem key={item.key}
          href={item.key === "chat" && chatRoomId ? "/chat?room=" + chatRoomId : item.href} active={active === item.key}>
          {item.label}
        </NavItem>)}
      </nav>
      <Link href="/mypage" className={styles.account} aria-current={active === "mypage" ? "page" : undefined}
        title="마이페이지">{nickname} 님</Link>
    </header>
  );
}
