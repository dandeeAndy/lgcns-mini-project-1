'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import { ConfirmDialog } from '../common/ConfirmDialog';
import ui from '../common/ui.module.css';
import styles from './til.module.css';
import { MarkdownView } from '../common/MarkdownView';
import { useTilIntegration } from './TilProvider';
import { errorMessage, type Category, type TilInput } from './types';

function localToday() {
  const date=new Date();
  return `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`;
}
function validate(value: TilInput) {
  const errors: Record<string,string>={};
  if(!value.title.trim()||value.title.length>100)errors.title='제목은 1자 이상 100자 이하로 입력하세요.';
  if(!value.content.trim()||value.content.length>20000)errors.content='본문은 1자 이상 20,000자 이하로 입력하세요.';
  if(!value.categoryId)errors.categoryId='과목을 선택해 주세요.';
  if(!value.studyDate||value.studyDate>localToday())errors.studyDate='학습 날짜는 오늘 이전(오늘 포함)으로 선택하세요.';
  return errors;
}
export function TilForm({ id }: { id?: number }) {
  const integration=useTilIntegration();const router=useRouter();
  const [value,setValue]=useState<TilInput>({title:'',content:'',categoryId:0,studyDate:''});
  const [initial,setInitial]=useState('');const [categories,setCategories]=useState<Category[]>([]);
  const [loading,setLoading]=useState(true);const [loadError,setLoadError]=useState('');
  const [error,setError]=useState('');const [errors,setErrors]=useState<Record<string,string>>({});
  const [pending,setPending]=useState(false);const [preview,setPreview]=useState(false);
  const [leave,setLeave]=useState(false);const [retry,setRetry]=useState(0);
  const dirty=Boolean(initial)&&JSON.stringify(value)!==initial;
  useEffect(()=>{
    if(!integration)return;
    let current=true;setLoading(true);setLoadError('');
    if(id!==undefined&&(!Number.isInteger(id)||id<1)){setLoadError('글을 찾을 수 없습니다.');setLoading(false);return;}
    Promise.all([integration.api.categories(),id===undefined?Promise.resolve(null):integration.api.detail(id)]).then(([cats,post])=>{
      if(!current)return;
      const next:TilInput=post?{title:post.title,content:post.content,categoryId:post.category.id,studyDate:post.studyDate}:{title:'',content:'',categoryId:0,studyDate:localToday()};
      setCategories(cats);setValue(next);setInitial(JSON.stringify(next));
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
  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();if(!integration||pending)return;
    const nextErrors=validate(value);setErrors(nextErrors);setError('');
    if(Object.keys(nextErrors).length)return;
    setPending(true);
    try {const post=id===undefined?await integration.api.create(value):await integration.api.update(id,value);setInitial(JSON.stringify(value));router.push(`/tils/${post.id}`);}
    catch(e){
      if(e&&typeof e==='object'&&'errors'in e&&typeof e.errors==='object'&&e.errors!==null){
        const fields:Record<string,string>={};for(const [key,message]of Object.entries(e.errors))if(typeof message==='string')fields[key]=message;setErrors(fields);
      }
      setError(errorMessage(e));setPending(false);
    }
  }
  if(loading)return <div role="status" className={styles.state}>입력 화면을 불러오는 중…</div>;
  if(loadError)return <div role="alert" className={styles.state}><p>{loadError}</p><button className={ui.button} onClick={()=>setRetry(v=>v+1)}>다시 시도</button></div>;
  return <form className={styles.form} onSubmit={submit} noValidate>
    <h1>{id===undefined?'새 TIL 쓰기':'TIL 수정'}</h1>
    {error&&<p role="alert" className={styles.fieldError}>{error}</p>}
    <fieldset disabled={pending} className={styles.formFields}>
      <div className={styles.metaFields}>
        <label className={styles.titleField}>제목<input value={value.title} maxLength={100} required aria-invalid={!!errors.title} aria-describedby={errors.title?'title-error':undefined} onChange={e=>setValue({...value,title:e.target.value})}/>{errors.title&&<span id="title-error" className={styles.fieldError}>{errors.title}</span>}</label>
        <label>과목<select value={value.categoryId} required aria-invalid={!!errors.categoryId} aria-describedby={errors.categoryId?'category-error':undefined} onChange={e=>setValue({...value,categoryId:Number(e.target.value)})}><option value={0}>과목 선택</option>{categories.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select>{errors.categoryId&&<span id="category-error" className={styles.fieldError}>{errors.categoryId}</span>}</label>
        <label>학습 날짜<input type="date" value={value.studyDate} max={localToday()} required aria-invalid={!!errors.studyDate} aria-describedby={errors.studyDate?'date-error':undefined} onChange={e=>setValue({...value,studyDate:e.target.value})}/>{errors.studyDate&&<span id="date-error" className={styles.fieldError}>{errors.studyDate}</span>}</label>
      </div>
      <div className={styles.editor}>
        <div className={styles.tabs} role="tablist" aria-label="본문 편집 모드"><button type="button" id="write-tab" role="tab" aria-selected={!preview} aria-controls="write-panel" onClick={()=>setPreview(false)}>작성</button><button type="button" id="preview-tab" role="tab" aria-selected={preview} aria-controls="preview-panel" onClick={()=>setPreview(true)}>미리보기</button></div>
        <div role="tabpanel" id="preview-panel" aria-labelledby="preview-tab" hidden={!preview} className={styles.preview}><MarkdownView content={value.content||'미리 볼 내용이 없습니다.'}/></div>
        <div role="tabpanel" id="write-panel" aria-labelledby="write-tab" hidden={preview}><textarea aria-label="TIL 본문" aria-invalid={!!errors.content} aria-describedby={errors.content?'content-error':'content-count'} maxLength={20000} value={value.content} placeholder="오늘 배운 내용을 마크다운으로 기록해 보세요." onChange={e=>setValue({...value,content:e.target.value})}/></div>
        {errors.content&&<p id="content-error" className={styles.fieldError}>{errors.content}</p>}
      </div>
      <div className={styles.footer}><p id="content-count">{value.content.length.toLocaleString('ko-KR')} / 20,000자 · 저장하면 학습 튜터가 이 글을 찾을 수 있게 색인돼요.</p><div className={styles.actions}><button type="button" className={ui.button} onClick={()=>dirty?setLeave(true):cancel()}>취소</button><button type="submit" className={`${ui.button} ${ui.primary}`}>{pending?'저장 중…':'저장'}</button></div></div>
    </fieldset>
    <ConfirmDialog open={leave} title="작성 중인 내용이 사라집니다" confirmLabel="나가기" onCancel={()=>setLeave(false)} onConfirm={cancel}>저장하지 않고 나가시겠어요?</ConfirmDialog>
  </form>;
}
