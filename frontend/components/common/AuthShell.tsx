import type { ReactNode } from "react";
import { AuthHeader } from "./Navigation";
import styles from "./styles/authShell.module.css";

export function AuthShell({ title, description, children, wide = false }: {
  title: string;
  description?: string;
  children: ReactNode;
  wide?: boolean;
}) {
  return <>
    <AuthHeader href="/tils" />
    <main className={styles.main}>
      <section className={wide ? styles.wideCard : styles.card} aria-labelledby="auth-title">
        <div className={styles.heading}>
          <h1 id="auth-title">{title}</h1>
          {description && <p>{description}</p>}
        </div>
        {children}
      </section>
    </main>
  </>;
}
