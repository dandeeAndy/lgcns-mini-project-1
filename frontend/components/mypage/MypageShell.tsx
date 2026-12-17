'use client';

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { AppLayout } from '../common/AppLayout';
import type { AppHeaderProps } from '../common/AppHeader';
import { Button } from '../common/Button';
import { useMypageIntegration } from './MypageProvider';
import { MypagePreview } from './preview/MypagePreview';
import { errorMessage, type Member } from './types';
import styles from './mypage.module.css';

interface MemberState {
  member: Member;
  setMember: (member: Member) => void;
  onLogout: () => void;
}
const MemberContext = createContext<MemberState | null>(null);
export function useMypageMember() { return useContext(MemberContext); }

// 헤더 메뉴에는 마이페이지 탭이 없어서 어느 탭도 강조하지 않습니다.
// FE2가 AppHeader의 active에 'mypage'(또는 선택값)를 더하면 이 값을 바꿔 주세요.
const NO_ACTIVE_TAB = 'mypage' as unknown as AppHeaderProps['active'];

export function MypageShell({ children }: { children: ReactNode }) {
  const integration = useMypageIntegration();
  if (!integration && process.env.NODE_ENV === 'development') {
    return <MypagePreview><MypageShell>{children}</MypageShell></MypagePreview>;
  }
  return <MypageLoader>{children}</MypageLoader>;
}

function MypageLoader({ children }: { children: ReactNode }) {
  const integration = useMypageIntegration();
  const [member, setMember] = useState<Member | null>(null);
  const [loadError, setLoadError] = useState('');
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    if (!integration) return;
    let current = true;
    integration.api.me()
      .then(value => { if (current) { setMember(value); setLoadError(''); } })
      .catch(error => { if (current) setLoadError(errorMessage(error)); });
    return () => { current = false; };
  }, [integration, retry]);

  const update = useCallback((value: Member) => setMember(value), []);

  let body: ReactNode;
  if (!integration) {
    body = <section className={styles.state} role="status"><h1>마이페이지 연결 준비</h1><p>잠시만 기다려 주세요</p></section>;
  } else if (loadError) {
    body = <section className={styles.state} role="alert">
      <p>{loadError}</p>
      <Button onClick={() => { setLoadError(''); setRetry(value => value + 1); }}>다시 시도</Button>
    </section>;
  } else if (!member) {
    body = <p className={styles.state} role="status">내 정보를 불러오는 중…</p>;
  } else {
    body = <MemberContext.Provider value={{ member, setMember: update, onLogout: integration.onLogout }}>
      {children}
    </MemberContext.Provider>;
  }

  return <AppLayout active={NO_ACTIVE_TAB} nickname={member ? member.nickname + ' 님' : '연결 대기'}>
    {body}
  </AppLayout>;
}
