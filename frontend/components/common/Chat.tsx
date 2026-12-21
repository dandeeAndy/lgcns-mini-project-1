'use client';

import Link from 'next/link';
import { useId, type ComponentProps, type ReactNode } from 'react';
import { Button } from './Button';
import s from './styles/tutor.module.css';

type Content = { children: ReactNode };
type Action = ComponentProps<'button'>;

export function ChatBubble({ sender, children }: Content & { sender: 'me' | 'tutor' }) {
  return <div className={s.bubble} data-sender={sender}>{children}</div>;
}

export function SourceChip({ href, children }: Content & { href?: string }) {
  return href ? <Link href={href} prefetch={false} className={s.source}>{children}</Link> :
    <span className={s.tag}>{children}</span>;
}

export function ToolTag({ children }: Content) {
  return <span className={s.tag}>{children}</span>;
}

export function TypingIndicator({ children = '내 TIL에서 찾는 중' }: Partial<Content>) {
  return <span className={s.typing} role="status">{children} …</span>;
}

export function ProcessSteps({ children, label = '처리 과정 보기', open, onOpenChange }: Content & {
  label?: string;
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
}) {
  return <details className={s.steps} open={open}>
    <summary onClick={onOpenChange ? event => {
      event.preventDefault();
      onOpenChange(!open);
    } : undefined}>{label}</summary>
    {children}
  </details>;
}

export function ExampleQuestion({ className = '', ...props }: Action) {
  return <button type="button" {...props} className={s.question + ' ' + className} />;
}

export function ChatHistoryItem({ className = '', children, ...props }: Action) {
  return <Button {...props} className={s.history + ' ' + className}><span>{children}</span></Button>;
}

export function ListIcon() {
  return <span className={s.listIcon} aria-hidden="true" />;
}

export function SidebarToggle({ expanded, ...props }: Action & { expanded: boolean }) {
  const label = expanded ? '지난 대화 접기' : '지난 대화 펼치기';
  return <Button {...props} className={s.iconButton} aria-expanded={expanded} title={label} aria-label={label}>
    <ListIcon />
  </Button>;
}

export function NewChatIcon() {
  return <span className={s.newChatIcon} aria-hidden="true" />;
}

export function NewChatButton(props: Action) {
  return <Button {...props} className={s.iconButton} title="새 대화" aria-label="새 대화">
    <NewChatIcon />
  </Button>;
}

interface ComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSend: (question: string) => void;
  pending?: boolean;
  maxLength?: number;
}

export function PromptComposer({ value, onChange, onSend, pending, maxLength = 500 }: ComposerProps) {
  const lengthId = useId();
  const disabled = pending || !value.trim() || value.length > maxLength;
  return (
    <form className={s.composer} onSubmit={event => {
      event.preventDefault();
      if (!disabled) onSend(value.trim());
    }}>
      <div className={s.draft} data-draft={value + " "}>
        <textarea aria-label="질문" aria-describedby={lengthId} placeholder="학습 질문을 입력하세요" rows={1}
          value={value} maxLength={maxLength} disabled={pending} onChange={event => onChange(event.target.value)}
          onKeyDown={event => {
            if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing && event.nativeEvent.keyCode !== 229) {
              event.preventDefault();
              event.currentTarget.form?.requestSubmit();
            }
          }} />
      </div>
      <span id={lengthId}>{value.length} / {maxLength}</span>
      <Button type="submit" variant="primary" disabled={disabled}>보내기</Button>
    </form>
  );
}
