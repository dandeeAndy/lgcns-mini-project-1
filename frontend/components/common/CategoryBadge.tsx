import styles from './styles/basic.module.css';

export function CategoryBadge({ name, compact = false }: { name: string; compact?: boolean }) {
  const color = ['AI', 'Spring', 'DB', 'Frontend', 'Java'].includes(name) ? name : 'Java';
  return <span className={styles.badge} data-category={color} data-compact={compact}>{name}</span>;
}
