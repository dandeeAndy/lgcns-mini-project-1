'use client';

import { PageButton } from '../../common/Controls';

import styles from '../../common/styles/til.module.css';

export interface TilPaginationProps {
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
}

export function TilPagination({ page, totalPages, onPageChange }: TilPaginationProps) {
  const pageCount = Math.max(1, totalPages);
  const pages = Array.from({ length: Math.min(5, pageCount) },
    (_, index) => Math.max(1, Math.min(page - 2, pageCount - 4)) + index);
  return <nav aria-label="목록 페이지" className={styles.pagination}>
    <PageButton disabled={page <= 1} onClick={() => onPageChange(page - 1)} aria-label="이전 페이지">‹</PageButton>
    {pages.map(number => <PageButton key={number}
      aria-current={number === page ? 'page' : undefined} onClick={() => onPageChange(number)}>{number}</PageButton>)}
    <PageButton disabled={page >= pageCount} onClick={() => onPageChange(page + 1)} aria-label="다음 페이지">›</PageButton>
  </nav>;
}
