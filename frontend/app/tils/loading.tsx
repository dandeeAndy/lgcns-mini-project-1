'use client';

import { usePathname } from 'next/navigation';
import styles from '../../components/common/styles/til.module.css';

export default function Loading() {
  const isNew = usePathname() === '/tils/new';
  return (
    <p className={styles.loading} role="status">
      {isNew ? '입력 화면을 불러오는 중…' : 'TIL을 불러오는 중…'}
    </p>
  );
}
