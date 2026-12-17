import { Suspense } from 'react';
import { TilList } from '../../components/til/list/TilList';

export default function Page() {
  return <Suspense fallback={<p role="status">TIL을 불러오는 중…</p>}><TilList/></Suspense>;
}
