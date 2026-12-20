<<<<<<< HEAD
import type { ReactNode } from "react";
import styles from "./styles/til.module.css";

export function PageLoading({ children }: { children: ReactNode }) {
  return <p className={styles.loading} role="status">{children}</p>;
=======
'use client';

import styles from './styles/til.module.css';

// 화면 이동 로딩과 데이터 로딩이 번갈아 나와도 원이 같은 박자로 돌도록 애니메이션 시작 시각을 맞춘다
function syncRotation(spinner: HTMLSpanElement | null) {
  if (!spinner) return;
  for (const animation of spinner.getAnimations()) {
    animation.startTime = 0;
  }
}

/** 화면을 불러오는 동안 보여 주는 로딩(돌아가는 원 + 문구). TIL 화면과 마이페이지가 함께 쓴다 */
export function PageLoading({ children }: { children: string }) {
  return (
    <div className={styles.loading} role="status">
      <span ref={syncRotation} className={styles.spinner} aria-hidden="true" />
      {children}
    </div>
  );
>>>>>>> 003700646b5e58fcd2d3188bd232be33c51fd2ac
}
