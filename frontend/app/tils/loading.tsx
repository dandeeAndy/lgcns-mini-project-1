'use client';

import { usePathname } from 'next/navigation';
import { TilLoading } from '../../components/til/TilLoading';

export default function Loading() {
  const isNew = usePathname() === '/tils/new';
  return (
    <TilLoading>
      {isNew ? '입력 화면을 불러오는 중…' : 'TIL을 불러오는 중…'}
    </TilLoading>
  );
}
