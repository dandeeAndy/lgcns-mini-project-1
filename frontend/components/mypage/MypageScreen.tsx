'use client';

import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Button } from '../common/Button';
import { FormField, Input } from '../common/Controls';
import { InfoRow, Toast } from '../common/Feedback';
import { useMypageIntegration } from './MypageProvider';
import { useMypageMember } from './MypageShell';
import { WithdrawButton } from './WithdrawButton';
import { NICKNAME_HINT, errorMessage, nicknameFieldError, statusOf, validateNickname } from './types';
import styles from './mypage.module.css';

const TOAST_MS = 2500;

export function MypageScreen() {
  const integration = useMypageIntegration();
  const state = useMypageMember();
  const [value, setValue] = useState(state?.member.nickname ?? '');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const [toast, setToast] = useState('');
  const saving = useRef(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(''), TOAST_MS);
    return () => clearTimeout(timer);
  }, [toast]);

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
      setError(nicknameFieldError(e) || errorMessage(e));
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
      <div className={styles.account}>
        <InfoRow label="아이디">{member.username}</InfoRow>
        <InfoRow label="이메일">{member.email}</InfoRow>
      </div>

      <form onSubmit={submit} noValidate aria-busy={pending}>
        <div className={styles.nicknameRow}>
          {/* 공용 FormField는 오류 문구만 보여 주므로, 오류가 없을 때는 같은 자리에 안내 문구를 회색으로 둔다 */}
          <FormField htmlFor="nickname" label="닉네임" error={error || NICKNAME_HINT}
            className={[styles.nicknameField, error ? '' : styles.hintOnly].join(' ')}>
            <Input ref={inputRef} id="nickname" value={value} maxLength={40} autoComplete="nickname"
              disabled={pending} aria-invalid={error ? true : undefined} aria-describedby="nickname-error"
              onChange={event => { setValue(event.target.value); if (error) setError(''); }} />
          </FormField>
          <Button type="submit" variant="primary" disabled={pending || unchanged} className={styles.save}>
            {pending ? '저장 중…' : '저장'}
          </Button>
        </div>
      </form>

      <div className={styles.actions}>
        <WithdrawButton />
        <Button onClick={onLogout}>로그아웃</Button>
      </div>
    </div>
    {/* 화면 아래 가운데에 띄워서 본문이 움직이지 않게 한다 */}
    <div className={styles.toastRegion}>{toast && <Toast>{toast}</Toast>}</div>
  </section>;
}
