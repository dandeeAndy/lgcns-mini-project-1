import styles from './ui.module.css';

export function CategoryBadge({ name }: { name: string }) {
  const color = ['AI', 'Spring', 'DB', 'Frontend', 'Java'].includes(name) ? name : 'Java';
  return <span className={styles.badge} data-category={color}>{name}</span>;
}
