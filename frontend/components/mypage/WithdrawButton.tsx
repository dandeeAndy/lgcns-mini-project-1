'use client';

import { useRef, useState } from 'react';
import { Button } from '../common/Button';
import { ConfirmDialog } from '../common/ConfirmDialog';
import { FormField, Input } from '../common/Controls';
import { useMypageIntegration } from './MypageProvider';
import { fieldError, statusOf } from './types';
import styles from './mypage.module.css';

/**
 * 회원 탈퇴 버튼과 확인 창 (POST /api/members/me/withdraw).
 * 실수로 누르거나 남이 누르는 것을 막으려고 공용 확인 창 안에서 비밀번호를 한 번 더 받는다.
 */
export function WithdrawButton() {
  const integration = useMypageIntegration();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const busy = useRef(false);
  const inputRef = useRef<HTMLInputElement>(null);

  if (!integration) return null;
  const { api, onWithdrawn, onLogout } = integration;

  function close() {
    setOpen(false); setPassword(''); setError('');
  }

  async function confirm() {
    if (busy.current) return;
    if (!password) { setError('비밀번호를 입력해 주세요.'); inputRef.current?.focus(); return; }
    busy.current = true; setPending(true); setError('');
    try {
      await api.withdraw(password);
      onWithdrawn();
      return; // 로그인 화면으로 이동하는 동안 버튼은 계속 잠가 둔다
    } catch (e) {
      if (statusOf(e) === 401) { onLogout(); return; }
      setError(fieldError(e, 'password') || '탈퇴하지 못했어요. 잠시 후 다시 시도해 주세요.');
      inputRef.current?.focus();
    }
    busy.current = false; setPending(false);
  }

  return <>
    <Button variant="dangerOutline" onClick={() => setOpen(true)}>회원 탈퇴</Button>
    <ConfirmDialog open={open} title="회원 탈퇴" confirmLabel="탈퇴하기" pending={pending}
      onCancel={close} onConfirm={confirm}>
      <p>탈퇴하면 내 TIL, 학습 튜터 대화 기록이 모두 지워지고 되돌릴 수 없어요.</p>
      <FormField htmlFor="withdraw-password" label="비밀번호 확인" error={error} className={styles.withdrawField}>
        <Input ref={inputRef} id="withdraw-password" type="password" value={password} autoComplete="current-password"
          disabled={pending} aria-invalid={error ? true : undefined}
          aria-describedby={error ? 'withdraw-password-error' : undefined}
          onChange={event => { setPassword(event.target.value); if (error) setError(''); }}
          onKeyDown={event => { if (event.key === 'Enter') { event.preventDefault(); void confirm(); } }} />
      </FormField>
    </ConfirmDialog>
  </>;
}
