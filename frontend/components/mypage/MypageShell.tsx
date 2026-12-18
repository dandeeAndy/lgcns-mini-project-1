'use client';

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { AppHeader } from '../common/AppHeader';
import { Button } from '../common/Button';
import { useMypageIntegration } from './MypageProvider';
import { MypagePreview } from './preview/MypagePreview';
import { MypageLoading } from './MypageLoading';
import { errorMessage, type Member } from './types';
import layout from '../common/styles/navigation.module.css';
import styles from './mypage.module.css';

interface MemberState {
  member: Member;
  setMember: (member: Member) => void;
  onLogout: () => void;
}
const MemberContext = createContext<MemberState | null>(null);
export function useMypageMember() { return useContext(MemberContext); }

export function MypageShell({ initialNickname, children }: { initialNickname?: string; children: ReactNode }) {
  const integration = useMypageIntegration();
  if (!integration && process.env.NODE_ENV === 'development') {
    return <MypagePreview><MypageShell initialNickname={initialNickname}>{children}</MypageShell></MypagePreview>;
  }
  return <MypageLoader initialNickname={initialNickname}>{children}</MypageLoader>;
}

function MypageLoader({ initialNickname, children }: { initialNickname?: string; children: ReactNode }) {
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
    body = <MypageLoading />;
  } else {
    body = <MemberContext.Provider value={{ member, setMember: update, onLogout: integration.onLogout }}>
      {children}
    </MemberContext.Provider>;
  }

  // 피그마처럼 흰 카드가 내용 크기만 차지하도록, 공용 AppLayout의 흰 상자(surface) 대신
  // 같은 헤더와 바탕만 쓰고 카드는 마이페이지 CSS에서 직접 그린다
  return <div className={layout.app}>
    <a className={layout.skip} href="#main-content">본문으로 이동</a>
    <AppHeader active="mypage" nickname={member?.nickname ?? initialNickname ?? ''} />
    <main id="main-content" className={layout.main}>{body}</main>
  </div>;
}
