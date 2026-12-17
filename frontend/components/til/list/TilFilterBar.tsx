'use client';

import type { Category } from '../types';
import styles from '../til.module.css';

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
      <button type="button" aria-pressed={category === 'all'} onClick={() => onCategoryChange('all')}>전체</button>
      {categories.map(cat => <button type="button" key={cat.id}
        aria-pressed={category === String(cat.id)} onClick={() => onCategoryChange(String(cat.id))}>{cat.name}</button>)}
    </div>
    <input aria-label="제목으로 검색" placeholder="제목으로 검색" value={search} onChange={event => onSearchChange(event.target.value)} />
  </div>;
}
