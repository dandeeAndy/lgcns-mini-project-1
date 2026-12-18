'use client';

import input from '../../common/styles/input.module.css';
import { FilterChip, Input } from '../../common/Controls';

import type { Category } from '../types';
import styles from '../../common/styles/til.module.css';

export interface TilFilterBarProps {
  categories: Category[];
  category: string;
  search: string;
  from: string;
  to: string;
  onCategoryChange: (category: string) => void;
  onSearchChange: (search: string) => void;
  onDateChange: (changes: { from?: string; to?: string }) => void;
}

export function TilFilterBar({ categories, category, search, from, to, onCategoryChange, onSearchChange, onDateChange }: TilFilterBarProps) {
  return <div className={styles.filters}>
    <div className={styles.chips}>
      <FilterChip aria-pressed={category === 'all'} onClick={() => onCategoryChange('all')}>전체</FilterChip>
      {categories.map(cat => <FilterChip key={cat.id}
        aria-pressed={category === String(cat.id)} onClick={() => onCategoryChange(String(cat.id))}>{cat.name}</FilterChip>)}
    </div>
    <Input className={input.compactInput + ' ' + styles.search} aria-label="제목으로 검색" placeholder="제목으로 검색" value={search} onChange={event => onSearchChange(event.target.value)} />
    <div className={styles.dateFilters}>
      <label>학습 시작일<Input type="date" value={from} max={to || undefined} onChange={event => onDateChange({ from: event.target.value })} /></label>
      <span aria-hidden="true">~</span>
      <label>학습 종료일<Input type="date" value={to} min={from || undefined} onChange={event => onDateChange({ to: event.target.value })} /></label>
      {(from || to) && <FilterChip onClick={() => onDateChange({ from: '', to: '' })}>날짜 초기화</FilterChip>}
    </div>
  </div>;
}
