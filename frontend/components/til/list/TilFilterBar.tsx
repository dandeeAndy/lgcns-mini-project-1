'use client';

import { useEffect, useRef, type ComponentProps } from 'react';
import { localToday } from '../form/formValidation';
import { Button } from '../../common/Button';
import basic from '../../common/styles/basic.module.css';
import input from '../../common/styles/input.module.css';
import { FilterChip, Input } from '../../common/Controls';

import type { Category } from '../types';
import styles from '../../common/styles/til.module.css';

function RangeDateInput(props: ComponentProps<'input'>) {
  return <Input {...props} type="date" className={input.compactInput} max={localToday()}
    inputMode="none"
    onClick={event => {
      if (typeof event.currentTarget.showPicker !== 'function') return;
      event.preventDefault();
      event.currentTarget.showPicker();
    }}
    onKeyDown={event => {
      if (event.key === 'Tab' || event.key === 'Escape') return;
      if (['Enter', ' ', 'ArrowDown'].includes(event.key)) {
        if (typeof event.currentTarget.showPicker !== 'function') return;
        event.currentTarget.showPicker();
      }
      event.preventDefault();
    }}
    onPaste={event => event.preventDefault()}
    onDrop={event => event.preventDefault()}
  />;
}

export interface TilFilterBarProps {
  categories: Category[];
  category: string;
  search: string;
  rangeOpen: boolean;
  setRangeOpen: (open: boolean) => void;
  dateMode: boolean;
  from: string;
  to: string;
  dateError: string;
  onModeChange: (dateMode: boolean) => void;
  onRangeChange: (from: string, to: string) => void;
  onCategoryChange: (category: string) => void;
  onSearchChange: (search: string) => void;
}

export function TilFilterBar({ categories, category, search, rangeOpen, setRangeOpen, dateMode, from, to, dateError, onModeChange, onRangeChange, onCategoryChange, onSearchChange }: TilFilterBarProps) {
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const label = from || to ? `${from} ~ ${to}` : '날짜 범위 선택';

  useEffect(() => {
    if (!dateMode || !rangeOpen) return;
    function closeOutside(event: Event) {
      if (event.target instanceof Node && !trigger.current?.contains(event.target)
        && !panel.current?.contains(event.target)) setRangeOpen(false);
    }
    function escape(event: KeyboardEvent) {
      if (event.key !== 'Escape') return;
      setRangeOpen(false);
      trigger.current?.focus();
    }
    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('focusin', closeOutside);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('pointerdown', closeOutside);
      document.removeEventListener('focusin', closeOutside);
      document.removeEventListener('keydown', escape);
    };
  }, [dateMode, rangeOpen, setRangeOpen]);

  return <div className={styles.filters}>
    <div className={styles.chips}>
      <FilterChip aria-pressed={category === 'all'} onClick={() => onCategoryChange('all')}>전체</FilterChip>
      {categories.map(cat => <FilterChip key={cat.id}
        aria-pressed={category === String(cat.id)} onClick={() => onCategoryChange(String(cat.id))}>{cat.name}</FilterChip>)}
    </div>
    <div className={styles.searchGroup} role="search" aria-label="내 TIL 검색">
      <div className={input.selectControl}>
        <select className={input.input + ' ' + input.compactInput} aria-label="검색 조건"
          value={dateMode ? 'date' : 'title'} onChange={e => onModeChange(e.target.value === 'date')}>
          <option value="title">제목</option>
          <option value="date">날짜</option>
        </select>
        <span aria-hidden="true">▾</span>
      </div>
      {dateMode ? <>
        <button ref={trigger} type="button" className={styles.rangeTrigger}
          aria-expanded={rangeOpen} aria-controls="til-date-range" title={label}
          onClick={() => setRangeOpen(!rangeOpen)}>
          <span>{label}</span>
          <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <rect x="3" y="5" width="18" height="16" rx="3" />
            <path d="M7 2v6m10-6v6M3 11h18" />
          </svg>
        </button>
        <div ref={panel} id="til-date-range" className={styles.rangePanel} hidden={!rangeOpen}>
          <label className={styles.dateField}>시작일
            <RangeDateInput value={from}
              onChange={e => onRangeChange(e.target.value, to)} />
          </label>
          <label className={styles.dateField}>종료일
            <RangeDateInput value={to}
              aria-invalid={!!dateError} aria-describedby={dateError ? 'range-error' : undefined}
              onChange={e => onRangeChange(from, e.target.value)} />
          </label>
          {dateError && <span className={input.fieldError} id="range-error" role="alert">{dateError}</span>}
          <Button className={basic.compactButton} disabled={!from && !to}
            onClick={() => onRangeChange('', '')}>초기화</Button>
        </div>
        {!rangeOpen && dateError && <span className={input.fieldError} role="alert">{dateError}</span>}
      </> : <Input className={input.compactInput} aria-label="제목으로 검색"
        placeholder="검색어 입력" value={search} onChange={event => onSearchChange(event.target.value)} />}
    </div>
  </div>;
}
