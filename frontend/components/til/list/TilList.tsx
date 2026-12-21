'use client';

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import { Button } from '../../common/Button';
import { TilListItem } from './TilListItem';
import { PageLoading } from '../../common/PageLoading';
import { TilFilterBar } from './TilFilterBar';
import { TilPagination } from './TilPagination';
import basic from '../../common/styles/basic.module.css';
import styles from '../../common/styles/til.module.css';
import { useTilIntegration } from '../TilProvider';
import { errorMessage, type Category, type TilPage } from '../types';

export function TilList() {
  const params = useSearchParams();
  const [rangeOpen, setRangeOpen] = useState(false);
  const [loadedCategory, setLoadedCategory] = useState<string | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const filters = new URLSearchParams(params.toString());
  filters.delete('mode');
  return <TilListContent key={filters.toString()} rangeOpen={rangeOpen} setRangeOpen={setRangeOpen}
    categories={categories} setCategories={setCategories} loadedCategory={loadedCategory} setLoadedCategory={setLoadedCategory} />;
}

function TilListContent({ categories, setCategories, rangeOpen, setRangeOpen, loadedCategory, setLoadedCategory }: {
  categories: Category[];
  setCategories: (items: Category[]) => void;
  loadedCategory: string | null;
  setLoadedCategory: (category: string) => void;
  rangeOpen: boolean;
  setRangeOpen: (open: boolean) => void;
}) {
  const api = useTilIntegration()?.api;
  const router = useRouter();
  const params = useSearchParams();
  const from = params.get('from') || undefined;
  const to = params.get('to') || undefined;
  const dateMode = !!(from || to || params.get('mode') === 'date');
  const query = dateMode ? '' : params.get('q') ?? '';
  const invalidRange = !!(from && to && from > to);
  const [serverDateError, setServerDateError] = useState('');
  const dateError = invalidRange ? '종료일은 시작일과 같거나 이후여야 합니다.' : serverDateError;
  const category = params.get('category') ?? 'all';
  const rawPage = Number(params.get('page') ?? 1);
  const page = Number.isInteger(rawPage) && rawPage > 0 ? rawPage : 1;
  const [search, setSearch] = useState(query);

  const [data, setData] = useState<TilPage | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [retry, setRetry] = useState(0);
  const searchEdited = useRef(false);
  const update = (changes: Record<string, string>) => {
    const next = new URLSearchParams(params.toString());
    for (const [key, value] of Object.entries(changes)) { if (value) next.set(key,value); else next.delete(key); }
    router.replace(`/tils?${next}`, { scroll: false });
  };
  useEffect(() => {
    if (!searchEdited.current || search === query) return;
    const timer = setTimeout(() => {
      if (!searchEdited.current) return;
      const next = new URLSearchParams(params.toString());
      if (search) next.set('q',search); else next.delete('q');
      next.set('page','1'); router.replace(`/tils?${next}`, { scroll:false });
    },300);
    return () => clearTimeout(timer);
  },[search,query,params,router]);
  useEffect(() => {
    if (!api) return;
    let current = true;
    const categoryId = category === 'all' ? undefined : Number(category);
    const categories = api.categories().then(cats => { if (current) setCategories(cats); });
    const posts = invalidRange ? null : api.list({
      categoryId: Number.isFinite(categoryId) ? categoryId : undefined,
      q: query, from, to, page: page - 1,
    });
    Promise.all([categories, posts])
      .then(([, result]) => { if (current) { setData(result); setError(''); } })
      .catch(e => {
        if (!current) return;
        if ((from || to) && e?.fields?.to) setServerDateError(e.fields.to);
        else setError(errorMessage(e));
      })
      .finally(() => {
        if (!current) return;
        setLoading(false);
        setLoadedCategory(category);
      });
    return () => { current=false; };
  },[api,category,query,page,retry,from,to,invalidRange,setCategories,setLoadedCategory]);
  const returningToAll = category === 'all' && loadedCategory !== 'all';
  if (loading && loadedCategory === null) return <PageLoading>TIL 목록을 불러오는 중⋯</PageLoading>;
  return <div className={styles.listPage}>
    <div className={styles.heading}><div><h1>내 TIL</h1><span>{loading ? '조회 중' : `총 ${data?.totalElements ?? 0}개`}</span></div><Link className={`${basic.button} ${basic.primary}`} href="/tils/new">+ 새 TIL 쓰기</Link></div>
    <TilFilterBar categories={categories} category={category} search={search}
      rangeOpen={rangeOpen} setRangeOpen={setRangeOpen}
      dateMode={dateMode} from={from ?? ''} to={to ?? ''} dateError={dateError}
      onModeChange={dates => {
        setRangeOpen(false);
        searchEdited.current = false;
        setSearch('');
        if (query || from || to) {
          update({ mode: dates ? 'date' : '', q: '', from: '', to: '', page: '1' });
          return;
        }
        const url = new URL(window.location.href);
        if (dates) url.searchParams.set('mode', 'date');
        else url.searchParams.delete('mode');
        window.history.replaceState(null, '', url);
      }}
      onRangeChange={(start, end) => update({ mode: 'date', from: start, to: end, q: '', page: '1' })}
      onCategoryChange={next => update({category:next,page:'1'})}
      onSearchChange={next => {searchEdited.current=true;setSearch(next);}} />
    {dateError ? null : loading && returningToAll ? (
      <div className={styles.empty}><PageLoading>TIL 목록 불러오는 중⋯</PageLoading></div>
    ) : loading ? <div className={styles.cards} role="status" aria-label="TIL 불러오는 중">{[1,2,3,4].map(i => <div key={i} className={styles.skeleton} />)}</div> : error ? <div className={styles.state} role="alert"><p>{error}</p><Button onClick={() => {setLoading(true);setError('');setRetry(v=>v+1);}}>다시 시도</Button></div> : <>
      {data?.content.length ? <div className={styles.cards}>{data.content.map(post => <TilListItem key={post.id} post={post} />)}</div> : <div className={styles.empty} role="status">{query || from || to ? '검색 결과가 없습니다.' : '새 TIL을 작성해보세요'}</div>}
      <TilPagination page={page} totalPages={data?.totalPages ?? 1} onPageChange={next => update({page:String(next)})} />
    </>}
  </div>;
}
