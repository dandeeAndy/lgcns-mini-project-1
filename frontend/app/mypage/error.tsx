'use client';

export default function Error({ retry }: { retry: () => void }) {
  return <section role="alert"><p>마이페이지를 불러오지 못했어요.</p><button onClick={() => retry()}>다시 시도</button></section>;
}
