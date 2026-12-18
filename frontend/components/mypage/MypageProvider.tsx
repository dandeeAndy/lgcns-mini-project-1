'use client';

import { createContext, useContext, type ReactNode } from 'react';
import type { MypageGateway } from './types';

export interface MypageIntegration {
  api: MypageGateway;
  /** 로그아웃 버튼: POST /api/auth/logout 뒤 토큰을 지우고 로그인 화면으로 보내 주세요 */
  onLogout: () => void;
  /** 탈퇴가 끝난 뒤: 로그인 쿠키를 지우고 로그인 화면으로 보내 주세요 */
  onWithdrawn: () => void;
}
const Context = createContext<MypageIntegration | null>(null);
/** FE1의 인증 확인이 끝난 뒤 /mypage 라우트를 이 Provider로 감싸 주세요 (TilProvider와 같은 방식). */
export function MypageProvider({ children, ...value }: MypageIntegration & { children: ReactNode }) {
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useMypageIntegration() { return useContext(Context); }
