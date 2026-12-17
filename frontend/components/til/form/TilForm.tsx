'use client';

import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import { ConfirmDialog } from '../../common/ConfirmDialog';
import { Button } from '../../common/Button';
import styles from '../til.module.css';
import { MarkdownView } from '../../common/MarkdownView';
import { useTilIntegration } from '../TilProvider';
import { errorMessage, type Category, type TilInput } from '../types';
import { localToday, validateTilInput as validate } from './formValidation';
export function TilForm({ id }: { id?: number }) {
  const integration=useTilIntegration();const router=useRouter();
  const [value,setValue]=useState<TilInput>({title:'',content:'',categoryId:0,studyDate:''});
  const [initial,setInitial]=useState('');const [categories,setCategories]=useState<Category[]>([]);
  const [loading,setLoading]=useState(true);const [loadError,setLoadError]=useState('');
  const [error,setError]=useState('');const [errors,setErrors]=useState<Record<string,string>>({});
  const [pending,setPending]=useState(false);
  const formRef=useRef<HTMLFormElement>(null);
  const saving=useRef(false);
  const [leave,setLeave]=useState(false);const [retry,setRetry]=useState(0);
  const dirty=Boolean(initial)&&JSON.stringify(value)!==initial;
  useEffect(()=>{
    if(!integration)return;
    let current=true;
    if(id!==undefined&&(!Number.isInteger(id)||id<1))return;
    Promise.all([integration.api.categories(),id===undefined?Promise.resolve(null):integration.api.detail(id)]).then(([cats,post])=>{
      if(!current)return;
      const next:TilInput=post?{title:post.title,content:post.content,categoryId:post.category.id,studyDate:post.studyDate}:{title:'',content:'',categoryId:0,studyDate:''};
      setLoadError('');setCategories(cats);setValue(next);setInitial(JSON.stringify(next));
    }).catch(e=>{if(current)setLoadError(errorMessage(e));}).finally(()=>{if(current)setLoading(false);});
    return ()=>{current=false;};
  },[integration,id,retry]);
  useEffect(()=>{
    if(!dirty||pending)return;
    const handler=(event:BeforeUnloadEvent)=>{event.preventDefault();};
    window.addEventListener('beforeunload',handler);
    return ()=>window.removeEventListener('beforeunload',handler);
  },[dirty,pending]);
  const cancel=()=>router.push(id===undefined?'/tils':`/tils/${id}`);
  function change<K extends keyof TilInput>(field:K,next:TilInput[K]) {
    const updated={...value,[field]:next};setValue(updated);
    if(errors[field])setErrors(previous=>({...previous,[field]:validate(updated)[field]??''}));
    setError('');
  }
  function focusFirstError() {
    requestAnimationFrame(()=>formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus());
  }
  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();if(!integration||saving.current)return;
    const nextErrors=validate(value);setErrors(nextErrors);setError('');
    if(Object.keys(nextErrors).length){focusFirstError();return;}
    saving.current=true;setPending(true);
    try {const post=id===undefined?await integration.api.create(value):await integration.api.update(id,value);setInitial(JSON.stringify(value));router.push(`/tils/${post.id}`);}
    catch(e){
      if(e&&typeof e==='object'&&'errors'in e&&typeof e.errors==='object'&&e.errors!==null){
        const fields:Record<string,string>={};for(const [key,message]of Object.entries(e.errors))if(typeof message==='string')fields[key]=message;setErrors(fields);
      }
      setError(errorMessage(e));setPending(false);saving.current=false;focusFirstError();
    }
  }
  if(id!==undefined&&(!Number.isInteger(id)||id<1))return <p role="alert">글을 찾을 수 없습니다.</p>;
  if(loading)return <div role="status" className={styles.state}>입력 화면을 불러오는 중…</div>;
  if(loadError)return <div role="alert" className={styles.state}><p>{loadError}</p><Button onClick={()=>{setLoading(true);setLoadError('');setRetry(v=>v+1);}}>다시 시도</Button></div>;
  return <form ref={formRef} className={styles.form} onSubmit={submit} noValidate aria-busy={pending}>
    <h1>{id===undefined?'새 TIL 쓰기':'TIL 수정'}</h1>
    {error&&<p role="alert" className={styles.fieldError}>{error}</p>}
    <fieldset disabled={pending} className={styles.formFields}>
      <div className={styles.metaFields}>
        <div className={styles.titleField}><label htmlFor="til-title">제목</label><input id="til-title" value={value.title} placeholder="제목을 입력하세요" maxLength={100} required aria-invalid={!!errors.title} aria-describedby="title-error" onChange={e=>change('title',e.target.value)}/><span id="title-error" className={styles.fieldError} aria-live="polite">{errors.title}</span></div>
        <div><label htmlFor="til-category">과목</label><div className={styles.selectControl}><select id="til-category" value={value.categoryId} required data-placeholder={!value.categoryId} aria-invalid={!!errors.categoryId} aria-describedby="category-error" onChange={e=>change('categoryId',Number(e.target.value))}><option value={0} disabled>과목 선택</option>{categories.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select><span aria-hidden="true">▾</span></div><span id="category-error" className={styles.fieldError} aria-live="polite">{errors.categoryId}</span></div>
        <div><label htmlFor="til-date">학습 날짜</label><input id="til-date" type="date" value={value.studyDate} max={localToday()} placeholder="YYYY-MM-DD" required aria-invalid={!!errors.studyDate} aria-describedby="date-error" onChange={e=>change('studyDate',e.target.value)}/><span id="date-error" className={styles.fieldError} aria-live="polite">{errors.studyDate}</span></div>
      </div>
      <div className={styles.editor}>
        <div className={styles.editorPane}><label className={styles.paneLabel} htmlFor="til-content">작성</label><div className={styles.writeBox}><textarea id="til-content" required aria-invalid={!!errors.content} aria-describedby={errors.content?'content-error':'content-count'} maxLength={20000} value={value.content} placeholder={errors.content?'':'오늘의 TIL을 적어보세요'} onChange={e=>change('content',e.target.value)}/>{errors.content&&<span id="content-error" role="alert" className={styles.contentError}>{errors.content}</span>}</div></div>
        <section className={styles.editorPane} aria-labelledby="preview-label"><h2 id="preview-label" className={styles.paneLabel}>미리보기</h2><div className={styles.preview}><MarkdownView content={value.content}/></div></section>
      </div>
      <div className={styles.footer}><p id="content-count">{value.content.length.toLocaleString('ko-KR')} / 20,000자 · 저장한 TIL은 학습 튜터가 찾아볼 수 있어요.</p><div className={styles.actions}><Button onClick={()=>dirty?setLeave(true):cancel()}>취소</Button><Button type="submit" variant="primary">{pending?'저장 중…':'저장'}</Button></div></div>
    </fieldset>
    <ConfirmDialog open={leave} title="작성 중인 내용이 사라집니다" confirmLabel="나가기" onCancel={()=>setLeave(false)} onConfirm={cancel}>저장하지 않고 나가시겠어요?</ConfirmDialog>
  </form>;
}
