import type { ReactNode } from 'react';
import s from './styles/info.module.css';

export function AlertBanner({ children }: { children: ReactNode }) {
  return <div className={s.alert} role="alert">{children}</div>;
}

export function Toast({ children, inline = false }: { children: ReactNode; inline?: boolean }) {
  return <div className={inline ? s.notice : s.toast} role="status">{children}</div>;
}

export function InfoRow({ label, children }: { label: string; children: ReactNode }) {
  return <dl className={s.row}><dt>{label}</dt><dd>{children}</dd></dl>;
}
