'use client';

import styles from '../common/styles/til.module.css';

// Keep route and data loaders on the same rotation timeline.
function syncRotation(spinner: HTMLSpanElement | null) {
  if (!spinner) return;
  for (const animation of spinner.getAnimations()) {
    animation.startTime = 0;
  }
}

export function TilLoading({ children }: { children: string }) {
  return (
    <div className={styles.loading} role="status">
      <span ref={syncRotation} className={styles.spinner} aria-hidden="true" />
      {children}
    </div>
  );
}
