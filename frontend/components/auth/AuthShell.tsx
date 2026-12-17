import type { ReactNode } from "react";
import { Brand } from "@/components/common/Brand";
import styles from "./auth.module.css";

export function AuthShell({ children, wide = false }: { children: ReactNode; wide?: boolean }) {
  return <>
    <header className={styles.header}><Brand href="/tils" /></header>
    <main className={styles.main}>
      <section className={wide ? styles.wideCard : styles.card}>{children}</section>
    </main>
  </>;
}
