'use client';

export default function Error({ reset }: { reset: () => void }) {
  return <section role="alert"><p>화면을 불러오지 못했어요.</p><button onClick={reset}>다시 시도</button></section>;
}
