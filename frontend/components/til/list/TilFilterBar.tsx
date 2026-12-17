'use client';

import input from '../../common/styles/input.module.css';
import { FilterChip, Input } from '../../common/Controls';

import type { Category } from '../types';
import styles from '../../common/styles/til.module.css';

export interface TilFilterBarProps {
  categories: Category[];
  category: string;
  search: string;
  onCategoryChange: (category: string) => void;
  onSearchChange: (search: string) => void;
}

export function TilFilterBar({ categories, category, search, onCategoryChange, onSearchChange }: TilFilterBarProps) {
  return <div className={styles.filters}>
    <div className={styles.chips}>
      <FilterChip aria-pressed={category === 'all'} onClick={() => onCategoryChange('all')}>전체</FilterChip>
      {categories.map(cat => <FilterChip key={cat.id}
        aria-pressed={category === String(cat.id)} onClick={() => onCategoryChange(String(cat.id))}>{cat.name}</FilterChip>)}
    </div>
    <Input className={input.compactInput + ' ' + styles.search} aria-label="제목으로 검색" placeholder="제목으로 검색" value={search} onChange={event => onSearchChange(event.target.value)} />
  </div>;
}
