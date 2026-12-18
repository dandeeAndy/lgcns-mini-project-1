import type { ReactNode } from "react";
import styles from "./styles/til.module.css";

export function PageLoading({ children }: { children: ReactNode }) {
  return <p className={styles.loading} role="status">{children}</p>;
}
