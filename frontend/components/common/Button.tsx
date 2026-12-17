'use client';

import type { ButtonHTMLAttributes } from 'react';
import styles from './styles/basic.module.css';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'secondary' | 'primary' | 'danger' | 'dangerOutline';
}

export function Button({ variant = 'secondary', className, type = 'button', ...props }: ButtonProps) {
  const variantClass = variant === 'secondary' ? '' : styles[variant];
  return <button {...props} type={type} className={[styles.button, variantClass, className].filter(Boolean).join(' ')} />;
}
