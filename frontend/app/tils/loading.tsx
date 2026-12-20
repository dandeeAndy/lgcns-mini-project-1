'use client';

import { usePathname } from 'next/navigation';
<<<<<<< HEAD
import { PageLoading } from '@/components/common/PageLoading';
=======
import { PageLoading } from '../../components/common/PageLoading';
>>>>>>> 003700646b5e58fcd2d3188bd232be33c51fd2ac

export default function Loading() {
  const pathname = usePathname();
  if (pathname === '/tils') return <PageLoading>TIL 목록을 불러오는 중⋯</PageLoading>;
  const isNew = pathname === '/tils/new';
  return (
    <PageLoading>
      {isNew ? '입력 화면을 불러오는 중…' : 'TIL을 불러오는 중…'}
    </PageLoading>
  );
}
