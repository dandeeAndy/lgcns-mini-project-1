'use client';

import type { ReactNode } from 'react';
import { TilProvider } from '../TilProvider';
import { previewGateway } from './previewGateway';

export function TilPreview({ children }: { children: ReactNode }) {
  return <TilProvider api={previewGateway} nickname="열공러">
    {children}
  </TilProvider>;
}
