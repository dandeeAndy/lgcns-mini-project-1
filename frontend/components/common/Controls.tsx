import type { ComponentProps, ReactNode } from 'react';
import navigation from './styles/navigation.module.css';
import styles from './styles/input.module.css';

export function Input({ className = '', ...props }: ComponentProps<'input'>) {
  return <input {...props} className={`${styles.input} ${className}`} />;
}

type FieldProps = {
  label: ReactNode;
  htmlFor: string;
  error?: string;
  errorId?: string;
  className?: string;
  children: ReactNode;
};

export function FormField({ label, htmlFor, error, errorId, className = '', children }: FieldProps) {
  return (
    <div className={`${styles.field} ${className}`}>
      <label htmlFor={htmlFor}>{label}</label>
      {children}
      <span id={errorId ?? htmlFor + '-error'} className={styles.fieldMessage} aria-live="polite">
        {error}
      </span>
    </div>
  );
}

type ButtonProps = ComponentProps<'button'>;

export function FilterChip({ className = '', ...props }: ButtonProps) {
  return <button type="button" {...props} className={`${styles.chip} ${className}`} />;
}

export function PageButton({ className = '', ...props }: ButtonProps) {
  return <button type="button" {...props} className={`${navigation.pageButton} ${className}`} />;
}

export function Tab({ className = '', ...props }: ButtonProps) {
  return <button type="button" {...props} className={`${styles.tab} ${className}`} />;
}
