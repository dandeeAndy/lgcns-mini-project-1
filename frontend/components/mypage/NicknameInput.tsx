'use client';

import type { InputHTMLAttributes, Ref } from 'react';
import styles from './mypage.module.css';

// 공용 입력칸이 생기기 전까지 쓰는 임시 컴포넌트입니다. props만 그리므로 components/common으로 옮기기 쉽습니다.
export interface NicknameInputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'id'> {
  id: string;
  label: string;
  /** 칸 아래 안내 문구 (오류가 없을 때) */
  hint: string;
  /** 칸 아래 오류 문구. 있으면 빨간 테두리 */
  error?: string;
  ref?: Ref<HTMLInputElement>;
}

export function NicknameInput({ id, label, hint, error, ref, ...props }: NicknameInputProps) {
  const messageId = id + '-message';
  return <div className={styles.field}>
    <label htmlFor={id}>{label}</label>
    <input {...props} ref={ref} id={id} aria-invalid={error ? true : undefined} aria-describedby={messageId} />
    <p id={messageId} className={error ? styles.error : styles.hint} role={error ? 'alert' : undefined}>
      {error || hint}
    </p>
  </div>;
}
