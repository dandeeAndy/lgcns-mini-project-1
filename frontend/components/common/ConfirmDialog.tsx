'use client';

import { useEffect, useRef, type ReactNode } from 'react';
import styles from './styles/til.module.css';
import { Button } from './Button';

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
      <Button disabled={pending} onClick={onCancel}>취소</Button>
      <Button variant="danger" disabled={pending} onClick={onConfirm}>{pending ? '처리 중…' : confirmLabel}</Button>
    </div>
  </dialog>;
}
