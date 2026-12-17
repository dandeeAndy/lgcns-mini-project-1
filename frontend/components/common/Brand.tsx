import Link from "next/link";
import styles from "./brand.module.css";

export function Brand({ href }: { href: string }) {
  return (
    <Link className={styles.brand} href={href}>
      <span className={styles.mark} aria-hidden="true" />
      TIL 학습 도우미
    </Link>
  );
}
