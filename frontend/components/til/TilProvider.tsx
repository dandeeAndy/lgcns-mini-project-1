'use client';

import { createContext, useContext, type ReactNode } from 'react';
import type { TilGateway } from './types';

export interface TilIntegration {
<<<<<<< HEAD
  api: TilGateway; nickname: string;
=======
  api: TilGateway;
  nickname: string;
  /** @deprecated 로그아웃은 마이페이지에서 처리하며, 기존 FE1 호출과의 호환을 위해 유지합니다. */
  onLogout?: () => void;
>>>>>>> 410cfd92e66cc3fa081f8fad034189a558c64538
}
const Context = createContext<TilIntegration | null>(null);
/** FE1의 인증 확인이 완료된 뒤 보호된 라우트를 이 Provider로 감싸 주세요. */
export function TilProvider({ children, ...value }: TilIntegration & { children: ReactNode }) {
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useTilIntegration() { return useContext(Context); }
