'use client';

import Link from 'next/link';
import type { ButtonHTMLAttributes, ComponentProps } from 'react';
import styles from './styles/basic.module.css';

type Appearance = {
  variant?: 'secondary' | 'primary' | 'danger' | 'dangerOutline' | 'text';
  size?: 'normal' | 'large';
  className?: string;
};

function buttonClasses({ variant = 'secondary', size = 'normal', className }: Appearance) {
  return [styles.button, styles[variant], size === 'large' && styles.large, className].filter(Boolean).join(' ');
}

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement>, Appearance {}

export function Button({ variant, size, className, type = 'button', ...props }: ButtonProps) {
  return <button {...props} type={type} className={buttonClasses({ variant, size, className })} />;
}

export function ButtonLink({ variant, size, className, ...props }: ComponentProps<typeof Link> & Appearance) {
  return <Link {...props} className={buttonClasses({ variant, size, className })} />;
}
