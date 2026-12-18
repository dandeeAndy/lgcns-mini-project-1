import { Suspense } from 'react';
import Loading from './loading';
import { TilList } from '../../components/til/list/TilList';

export default function Page() {
  return <Suspense fallback={<Loading />}><TilList/></Suspense>;
}
