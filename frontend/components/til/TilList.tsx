'use client';

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import { CategoryBadge } from '../common/CategoryBadge';
import ui from '../common/ui.module.css';
import styles from './til.module.css';
import { useTilIntegration } from './TilProvider';
import { errorMessage, type Category, type TilPage } from './types';

export function TilList() {
  const integration = useTilIntegration();
  const router = useRouter();
  const params = useSearchParams();
  const query = params.get('q') ?? '';
  const category = params.get('category') ?? 'all';
  const rawPage = Number(params.get('page') ?? 1);
  const page = Number.isInteger(rawPage) && rawPage > 0 ? rawPage : 1;
  const [search, setSearch] = useState(query);
  const [categories, setCategories] = useState<Category[]>([]);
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
  useEffect(() => { setSearch(query); searchEdited.current = false; }, [query]);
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
    let current = true; setLoading(true); setError('');
    const categoryId = category === 'all' ? undefined : Number(category);
    Promise.all([integration.api.categories(),integration.api.list({categoryId:Number.isFinite(categoryId) ? categoryId : undefined,q:query,page:page-1,size:10})])
      .then(([cats,posts]) => { if(current) { setCategories(cats); setData(posts); } })
      .catch(e => { if(current) setError(errorMessage(e)); })
      .finally(() => { if(current) setLoading(false); });
    return () => { current=false; };
  },[integration,category,query,page,retry]);
  return <div className={styles.listPage}>
    <div className={styles.heading}><div><h1>내 TIL</h1><span>총 {data?.totalElements ?? 0}개</span></div><Link className={`${ui.button} ${ui.primary}`} href="/tils/new">+ 새 TIL 쓰기</Link></div>
    <div className={styles.filters}><div className={styles.chips}>
      <button type="button" aria-pressed={category === 'all'} onClick={() => update({category:'all',page:'1'})}>전체</button>
      {categories.map(cat => <button type="button" key={cat.id} aria-pressed={category === String(cat.id)} onClick={() => update({category:String(cat.id),page:'1'})}>{cat.name}</button>)}
    </div><input aria-label="제목으로 검색" placeholder="제목으로 검색" value={search} onChange={e => {searchEdited.current=true;setSearch(e.target.value);}} /></div>
    {loading ? <div className={styles.cards} role="status" aria-label="TIL 불러오는 중">{[1,2,3,4].map(i => <div key={i} className={styles.skeleton} />)}</div> : error ? <div className={styles.state} role="alert"><p>{error}</p><button className={ui.button} onClick={() => setRetry(v=>v+1)}>다시 시도</button></div> : !data?.content.length ? <div className={styles.state}><p>{query || category !== 'all' ? '조건에 맞는 TIL이 없습니다.' : '첫 TIL을 써 보세요'}</p><Link className={`${ui.button} ${ui.primary}`} href="/tils/new">새 TIL 쓰기</Link></div> : <>
      <div className={styles.cards}>{data.content.map(post => <Link className={styles.card} key={post.id} href={`/tils/${post.id}`}><div className={styles.cardContent}><div className={styles.cardMeta}><CategoryBadge name={post.category.name}/><time dateTime={post.studyDate}>{post.studyDate}</time></div><h2>{post.title}</h2><p>{post.content.replace(/[#*`>]/g,'')}</p></div><span className={styles.index} data-indexed={post.indexed}>{post.indexed ? '색인됨' : '색인 중'}</span></Link>)}</div>
      <nav aria-label="목록 페이지" className={styles.pagination}><button disabled={page<=1} onClick={() => update({page:String(page-1)})} aria-label="이전 페이지">‹</button>{Array.from({length:Math.min(5,data.totalPages)},(_,i)=> Math.max(1,Math.min(page-2,data.totalPages-4))+i).map(n=><button key={n} aria-current={n===page?'page':undefined} onClick={()=>update({page:String(n)})}>{n}</button>)}<button disabled={page>=data.totalPages} onClick={()=>update({page:String(page+1)})} aria-label="다음 페이지">›</button></nav>
    </>}
  </div>;
}
