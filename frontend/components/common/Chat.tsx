'use client';

import Link from 'next/link';
import type { ComponentProps, ReactNode } from 'react';
import { Button } from './Button';
import s from './styles/tutor.module.css';

type Content = { children: ReactNode };
type Action = ComponentProps<'button'>;

export function ChatBubble({ sender, children }: Content & { sender: 'me' | 'tutor' }) {
  return <div className={s.bubble} data-sender={sender}>{children}</div>;
}

export function SourceChip({ href, children }: Content & { href: string }) {
  return <Link href={href} className={s.source}>{children}</Link>;
}

export function ToolTag({ children }: Content) {
  return <span className={s.tag}>{children}</span>;
}

export function TypingIndicator({ children = '내 TIL에서 찾는 중' }: Partial<Content>) {
  return <span className={s.typing} role="status">{children} …</span>;
}

export function ProcessSteps({ children, label = '처리 과정 보기' }: Content & { label?: string }) {
  return <details className={s.steps}><summary>{label}</summary>{children}</details>;
}

export function ExampleQuestion({ className = '', ...props }: Action) {
  return <button type="button" {...props} className={s.question + ' ' + className} />;
}

export function ChatHistoryItem({ className = '', ...props }: Action) {
  return <button type="button" {...props} className={s.history + ' ' + className} />;
}

export function ListIcon() {
  return <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none">
    <path d="M3 6h18M3 12h18M3 18h18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
  </svg>;
}

export function SidebarToggle({ expanded, onClick }: { expanded: boolean; onClick: Action['onClick'] }) {
  return <button type="button" className={s.toggle} aria-expanded={expanded} onClick={onClick}
    aria-label={expanded ? '대화 목록 닫기' : '대화 목록 열기'}><ListIcon /></button>;
}

interface ComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSend: (question: string) => void;
  pending?: boolean;
  maxLength?: number;
}

export function PromptComposer({ value, onChange, onSend, pending, maxLength = 500 }: ComposerProps) {
  const disabled = pending || !value.trim() || value.length > maxLength;
  return (
    <form className={s.composer} onSubmit={event => {
      event.preventDefault();
      if (!disabled) onSend(value.trim());
    }}>
      <input aria-label="학습 튜터 질문" placeholder="내 TIL에 대해 물어보세요"
        value={value} maxLength={maxLength} disabled={pending}
        onChange={event => onChange(event.target.value)} />
      <span>{value.length} / {maxLength}</span>
      <Button type="submit" variant="primary" disabled={disabled}>보내기</Button>
    </form>
  );
}
