'use client';

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import { Button } from '../../common/Button';
import { TilListItem } from './TilListItem';
import { TilFilterBar } from './TilFilterBar';
import { TilPagination } from './TilPagination';
import basic from '../../common/styles/basic.module.css';
import styles from '../../common/styles/til.module.css';
import { useTilIntegration } from '../TilProvider';
import { errorMessage, type Category, type TilPage } from '../types';

export function TilList() {
  const params = useSearchParams();
  return <TilListContent key={params.toString()} />;
}

function TilListContent() {
  const integration = useTilIntegration();
  const router = useRouter();
  const params = useSearchParams();
  const query = params.get('q') ?? '';
  const category = params.get('category') ?? 'all';
  const from = params.get('from') ?? '';
  const to = params.get('to') ?? '';
  const dateError = from && to && from > to ? '학습 시작일은 종료일 이전이어야 합니다.' : '';
  const rawPage = Number(params.get('page') ?? 1);
  const page = Number.isInteger(rawPage) && rawPage > 0 ? rawPage : 1;
  const [search, setSearch] = useState(query);
  const [categories, setCategories] = useState<Category[]>([]);
  const [data, setData] = useState<TilPage | null>(null);
  const [error, setError] = useState(dateError);
  const [loading, setLoading] = useState(!dateError);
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
      const next = new URLSearchParams(params.toString());
      if (search) next.set('q',search); else next.delete('q');
      next.set('page','1'); router.replace(`/tils?${next}`, { scroll:false });
    },300);
    return () => clearTimeout(timer);
  },[search,query,params,router]);
  useEffect(() => {
    if (!integration) return;
    let current = true;
    const categoryId = category === 'all' ? undefined : Number(category);
    if (dateError) return;
    Promise.all([integration.api.categories(),integration.api.list({categoryId:Number.isFinite(categoryId) ? categoryId : undefined,q:query,page:page-1,from:from||undefined,to:to||undefined})])
      .then(([cats,posts]) => { if(current) { setCategories(cats); setData(posts); setError(''); } })
      .catch(e => { if(current) setError(errorMessage(e)); })
      .finally(() => { if(current) setLoading(false); });
    return () => { current=false; };
  },[integration,category,query,page,from,to,dateError,retry]);
  return <div className={styles.listPage}>
    <div className={styles.heading}><div><h1>내 TIL</h1><span>총 {data?.totalElements ?? 0}개</span></div><Link className={`${basic.button} ${basic.primary}`} href="/tils/new">+ 새 TIL 쓰기</Link></div>
    <TilFilterBar categories={categories} category={category} search={search} from={from} to={to}
      onDateChange={changes => update({...changes,page:'1'})}
      onCategoryChange={next => update({category:next,page:'1'})}
      onSearchChange={next => {searchEdited.current=true;setSearch(next);}} />
    {loading ? <div className={styles.cards} role="status" aria-label="TIL 불러오는 중">{[1,2,3,4].map(i => <div key={i} className={styles.skeleton} />)}</div> : error ? <div className={styles.state} role="alert"><p>{error}</p>{!dateError && <Button onClick={() => {setLoading(true);setError('');setRetry(v=>v+1);}}>다시 시도</Button>}</div> : <>
      {data?.content.length ? <div className={styles.cards}>{data.content.map(post => <TilListItem key={post.id} post={post} />)}</div> : <div className={styles.empty} role="status">{query ? '검색 결과가 없습니다.' : '새 TIL을 작성해보세요'}</div>}
      <TilPagination page={page} totalPages={data?.totalPages ?? 1} onPageChange={next => update({page:String(next)})} />
    </>}
  </div>;
}
