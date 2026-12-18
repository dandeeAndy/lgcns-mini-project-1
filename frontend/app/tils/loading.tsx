'use client';

import { usePathname } from 'next/navigation';
import { PageLoading } from '@/components/common/PageLoading';

export default function Loading() {
  const isNew = usePathname() === '/tils/new';
  return (
    <PageLoading>
      {isNew ? '입력 화면을 불러오는 중…' : 'TIL을 불러오는 중…'}
    </PageLoading>
  );
}
