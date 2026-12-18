'use client';

import styles from './styles/til.module.css';

// Keep route and data loaders on the same rotation timeline.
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
}
