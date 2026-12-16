'use client';

import { useEffect, useRef, type ReactNode } from 'react';
import styles from './ui.module.css';

export function ConfirmDialog({ open, title, children, confirmLabel, pending = false, onCancel, onConfirm }: {
  open: boolean; title: string; children: ReactNode; confirmLabel: string;
  pending?: boolean; onCancel: () => void; onConfirm: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);
  return <dialog ref={ref} className={styles.dialog} aria-labelledby="confirm-title" onCancel={event => { event.preventDefault(); if (!pending) onCancel(); }}>
    <h2 id="confirm-title">{title}</h2><div className={styles.dialogBody}>{children}</div>
    <div className={styles.dialogActions}>
      <button className={styles.button} disabled={pending} onClick={onCancel} type="button">취소</button>
      <button className={`${styles.button} ${styles.danger}`} disabled={pending} onClick={onConfirm} type="button">{pending ? '처리 중…' : confirmLabel}</button>
    </div>
  </dialog>;
}
