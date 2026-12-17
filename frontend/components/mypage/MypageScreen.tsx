'use client';

import { useCallback, useRef, useState, type FormEvent } from 'react';
import { Button } from '../common/Button';
import { useMypageIntegration } from './MypageProvider';
import { useMypageMember } from './MypageShell';
import { NicknameInput } from './NicknameInput';
import { Toast } from './Toast';
import { NICKNAME_HINT, errorMessage, nicknameFieldError, statusOf, validateNickname } from './types';
import styles from './mypage.module.css';

export function MypageScreen() {
  const integration = useMypageIntegration();
  const state = useMypageMember();
  const [value, setValue] = useState(state?.member.nickname ?? '');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const [toast, setToast] = useState('');
  const saving = useRef(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const closeToast = useCallback(() => setToast(''), []);

  if (!integration || !state) return null;
  const { member, setMember, onLogout } = state;
  const unchanged = value.trim() === member.nickname;

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!integration || !state || saving.current || unchanged) return;
    const invalid = validateNickname(value);
    if (invalid) { setError(invalid); inputRef.current?.focus(); return; }
    saving.current = true; setPending(true); setError('');
    try {
      const updated = await integration.api.changeNickname(value.trim());
      setMember(updated);
      setValue(updated.nickname);
      setToast('닉네임을 바꿨어요.');
    } catch (e) {
      const field = nicknameFieldError(e);
      setError(field || errorMessage(e));
      if (statusOf(e) === 401) onLogout();
      inputRef.current?.focus();
    } finally {
      saving.current = false; setPending(false);
    }
  }

  return <section className={styles.page} aria-labelledby="mypage-title">
    <h1 id="mypage-title">마이페이지</h1>
    <div className={styles.card}>
      <h2>계정 정보</h2>
      <dl className={styles.account}>
        <div><dt>아이디</dt><dd>{member.username}</dd></div>
        <div><dt>이메일</dt><dd>{member.email}</dd></div>
      </dl>

      <form className={styles.nicknameForm} onSubmit={submit} noValidate aria-busy={pending}>
        <div className={styles.nicknameRow}>
          <NicknameInput ref={inputRef} id="nickname" label="닉네임" hint={NICKNAME_HINT} error={error}
            value={value} maxLength={40} autoComplete="nickname" disabled={pending}
            onChange={event => { setValue(event.target.value); if (error) setError(''); }} />
          <Button type="submit" variant="primary" disabled={pending || unchanged} className={styles.save}>
            {pending ? '저장 중…' : '저장'}
          </Button>
        </div>
      </form>

      <div className={styles.actions}>
        <Button onClick={onLogout}>로그아웃</Button>
      </div>
    </div>
    <Toast message={toast} onClose={closeToast} />
  </section>;
}
