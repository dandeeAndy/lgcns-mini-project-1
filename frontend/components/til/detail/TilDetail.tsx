'use client';

import { PageLoading } from '../../common/PageLoading';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { CategoryBadge } from '../../common/CategoryBadge';
import { ConfirmDialog } from '../../common/ConfirmDialog';
import { Button } from '../../common/Button';
import input from '../../common/styles/input.module.css';
import basic from '../../common/styles/basic.module.css';
import styles from '../../common/styles/til.module.css';
import { MarkdownView } from '../../common/MarkdownView';
import { useTilIntegration } from '../TilProvider';
import { errorMessage, type TilPost } from '../types';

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
    let current=true;
    if(!Number.isInteger(id)||id<1) return;
    integration.api.detail(id).then(value=>{if(current){setPost(value);setError('');}}).catch(e=>{if(current)setError(errorMessage(e));}).finally(()=>{if(current)setLoading(false);});
    return ()=>{current=false;};
  },[integration,id,retry]);
  const [savingTask, setSavingTask] = useState(false);
  const [taskError, setTaskError] = useState('');

  async function saveTask(content: string) {
    if (!integration || !post || post.id !== id || pending || savingTask) return;
    const { title, categoryId, studyDate } = post;
    setSavingTask(true);
    setTaskError('');
    setPost({ ...post, content });
    try {
      const saved = await integration.api.update(id, { title, categoryId, studyDate, content });
      setPost(saved);
    } catch (failure) {
      setPost(post);
      setTaskError('체크 상태를 저장하지 못했습니다. ' + errorMessage(failure));
    } finally {
      setSavingTask(false);
    }
  }

  async function remove() {
    if(!integration||pending)return;
    setPending(true);setDeleteError('');
    try {await integration.api.remove(id);router.push('/tils');}
    catch(e){setDeleteError(errorMessage(e));setPending(false);}
  }
  if(!Number.isInteger(id)||id<1)return <p role="alert">글을 찾을 수 없습니다.</p>;
  if (loading) return <PageLoading>TIL을 불러오는 중…</PageLoading>;
  if(error||!post)return <div className={styles.state} role="alert"><p>{error||'글을 찾을 수 없습니다.'}</p><Link className={basic.button} href="/tils">목록으로 돌아가기</Link> <Button onClick={()=>{setLoading(true);setError('');setRetry(v=>v+1);}}>다시 시도</Button></div>;
  return <article className={styles.detail}>
    <Link className={styles.back} href="/tils">← 내 TIL</Link>
    <CategoryBadge name={post.categoryName}/><h1>{post.title}</h1>
    <div className={styles.detailMeta}><p>학습 날짜 <time dateTime={post.studyDate}>{post.studyDate}</time></p><div className={styles.actions}><Link aria-disabled={savingTask} onClick={event => { if (savingTask) event.preventDefault(); }} className={basic.button + ' ' + basic.compactButton} href={`/tils/${id}/edit`}>수정</Link><Button className={basic.compactButton} disabled={savingTask} variant="dangerOutline" onClick={()=>{setDeleteError('');setConfirm(true);}}>삭제</Button></div></div>
    {taskError && <p role="alert" className={input.fieldError}>{taskError}</p>}
    <MarkdownView content={post.content} onContentChange={saveTask} disabled={savingTask || pending} />
    <ConfirmDialog open={confirm} title="이 TIL을 삭제할까요?" confirmLabel="삭제" pending={pending} onCancel={()=>setConfirm(false)} onConfirm={remove}>
      삭제하면 되돌릴 수 없고, 학습 튜터도 이 글을 더 이상 찾지 않습니다.
      {deleteError&&<p role="alert" className={input.fieldError}>{deleteError}</p>}
    </ConfirmDialog>
  </article>;
}
