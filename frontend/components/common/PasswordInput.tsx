'use client';

import { useState, type ComponentProps } from 'react';
import { Button } from './Button';
import { Input } from './Controls';
import styles from './styles/input.module.css';

export function PasswordInput({ id, label, ...props }: ComponentProps<typeof Input> & { id: string; label: string }) {
  const [visible, setVisible] = useState(false);
  const action = visible ? '숨기기' : '보기';
  return <div className={styles.passwordRow}>
    <Input {...props} id={id} className={styles.passwordInput} type={visible ? 'text' : 'password'} />
    <Button variant="text" className={styles.passwordToggle} aria-controls={id}
      aria-label={label + ' ' + action} aria-pressed={visible} onClick={() => setVisible(!visible)}>
      {action}
    </Button>
  </div>;
}
