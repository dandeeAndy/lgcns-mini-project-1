'use client';

import { createContext, useContext, type ReactNode } from 'react';
import type { TilGateway } from './types';

export interface TilIntegration {
  api: TilGateway; nickname: string; onLogout: () => void;
}
const Context = createContext<TilIntegration | null>(null);
/** FE1의 인증 확인이 완료된 뒤 보호된 라우트를 이 Provider로 감싸 주세요. */
export function TilProvider({ children, ...value }: TilIntegration & { children: ReactNode }) {
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useTilIntegration() { return useContext(Context); }
