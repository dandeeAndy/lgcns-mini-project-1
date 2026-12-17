<<<<<<< HEAD
import Link from "next/link";
export default function TilsPage() {
  return (
    <main style={{ maxWidth: 800, margin: "0 auto", padding: "32px 20px" }}>
      <h1 style={{ marginTop: 32 }}>내 TIL</h1>
      <p style={{ marginTop: 12 }}>TIL 목록 화면을 준비 중이에요.</p>
      <p style={{ marginTop: 20 }}><Link href="/chat">학습 튜터로 이동</Link></p>
    </main>
  );
=======
import { Suspense } from 'react';
import { TilList } from '../../components/til/list/TilList';

export default function Page() {
  return <Suspense fallback={<p role="status">TIL을 불러오는 중…</p>}><TilList/></Suspense>;
>>>>>>> d151a9dc1cb8623edcb04f698d474bf216ea65dd
}
