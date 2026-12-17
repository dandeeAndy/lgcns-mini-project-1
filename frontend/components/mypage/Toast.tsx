'use client';

import { useEffect } from 'react';
import styles from './mypage.module.css';

// 공용 토스트가 생기기 전까지 쓰는 임시 컴포넌트입니다. 화면 아래 가운데에 떠 있어서 본문을 밀지 않습니다.
export function Toast({ message, onClose, duration = 2500 }: { message: string; onClose: () => void; duration?: number }) {
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(onClose, duration);
    return () => clearTimeout(timer);
  }, [message, onClose, duration]);
  return <div className={styles.toastRegion} role="status" aria-live="polite">
    {message && <p className={styles.toast}>{message}</p>}
  </div>;
}
