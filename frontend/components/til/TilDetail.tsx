'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { CategoryBadge } from '../common/CategoryBadge';
import { ConfirmDialog } from '../common/ConfirmDialog';
import ui from '../common/ui.module.css';
import styles from './til.module.css';
import { MarkdownView } from '../common/MarkdownView';
import { useTilIntegration } from './TilProvider';
import { errorMessage, type TilPost } from './types';

export function TilDetail({ id }: { id: number }) {
  const integration = useTilIntegration();
  const router = useRouter();
  const [post,setPost] = useState<TilPost | null>(null);
  const [error,setError] = useState('');
  const [loading,setLoading] = useState(true);
  const [retry,setRetry] = useState(0);
  const [confirm,setConfirm] = useState(false);
  const [pending,setPending] = useState(false);
  const [deleteError,setDeleteError] = useState('');
  useEffect(() => {
    if(!integration) return;
    let current=true; setLoading(true);setError('');
    if(!Number.isInteger(id)||id<1) {setError('글을 찾을 수 없습니다.');setLoading(false);return;}
    integration.api.detail(id).then(value=>{if(current)setPost(value);}).catch(e=>{if(current)setError(errorMessage(e));}).finally(()=>{if(current)setLoading(false);});
    return ()=>{current=false;};
  },[integration,id,retry]);
  async function remove() {
    if(!integration||pending)return;
    setPending(true);setDeleteError('');
    try {await integration.api.remove(id);router.push('/tils');}
    catch(e){setDeleteError(errorMessage(e));setPending(false);}
  }
  if(loading)return <div className={styles.state} role="status">TIL을 불러오는 중…</div>;
  if(error||!post)return <div className={styles.state} role="alert"><p>{error||'글을 찾을 수 없습니다.'}</p><Link className={ui.button} href="/tils">목록으로 돌아가기</Link> <button className={ui.button} onClick={()=>setRetry(v=>v+1)}>다시 시도</button></div>;
  return <article className={styles.detail}>
    <Link className={styles.back} href="/tils">← 내 TIL</Link>
    <CategoryBadge name={post.category.name}/><h1>{post.title}</h1>
    <div className={styles.detailMeta}><p>학습 날짜 <time dateTime={post.studyDate}>{post.studyDate}</time>{post.updatedAt && <> · 수정 {post.updatedAt.slice(5,10).replace('-','/')}</>}</p><div className={styles.actions}><Link className={ui.button} href={`/tils/${id}/edit`}>수정</Link><button className={`${ui.button} ${ui.dangerOutline}`} onClick={()=>{setDeleteError('');setConfirm(true);}}>삭제</button></div></div>
    <MarkdownView content={post.content}/>
    <ConfirmDialog open={confirm} title="이 TIL을 삭제할까요?" confirmLabel="삭제" pending={pending} onCancel={()=>setConfirm(false)} onConfirm={remove}>
      삭제하면 되돌릴 수 없고, 학습 튜터도 이 글을 더 이상 찾지 않습니다.
      {deleteError&&<p role="alert" className={styles.fieldError}>{deleteError}</p>}
    </ConfirmDialog>
  </article>;
}
