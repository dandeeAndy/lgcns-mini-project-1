import type { ReactNode } from "react";
import { AuthHeader } from "./Navigation";
import styles from "./styles/authShell.module.css";

export function AuthShell({ title, back, centered, recovery, children, wide = false }: {
  title: string;
  back?: ReactNode;
  centered?: boolean;
  recovery?: boolean;
  children: ReactNode;
  wide?: boolean;
}) {
  return <>
    <AuthHeader href="/tils" />
    <main className={styles.main}>
      <section className={wide ? styles.wideCard : styles.card} data-centered={centered || undefined} data-recovery={recovery || undefined} aria-labelledby="auth-title">
        <div className={styles.heading}>
          {back}
          <h1 id="auth-title">{title}</h1>
        </div>
        {children}
      </section>
    </main>
  </>;
}
