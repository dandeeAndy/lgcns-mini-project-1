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
  hint?: string;
  compact?: boolean;
  className?: string;
  children: ReactNode;
};

export function FormField({ label, htmlFor, error, errorId, hint, compact, className = '', children }: FieldProps) {
  return (
    <div className={`${styles.field} ${className}`} data-compact={compact || undefined}>
      <label htmlFor={htmlFor}>{label}</label>
      {children}
      {(!compact || error || hint) && <span id={errorId ?? htmlFor + '-error'} className={styles.fieldMessage}
        data-hint={!error && hint ? true : undefined} aria-live="polite">{error ?? hint}</span>}
    </div>
  );
}

export function Checkbox({ children, ...props }: Omit<ComponentProps<'input'>, 'type'> & { children: ReactNode }) {
  return <label className={styles.checkbox}><input {...props} type="checkbox" />{children}</label>;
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
