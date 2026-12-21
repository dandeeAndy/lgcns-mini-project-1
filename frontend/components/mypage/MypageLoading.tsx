'use client';

import { PageLoading } from '../common/PageLoading';
import styles from './mypage.module.css';

/**
 * 마이페이지 로딩 화면. TIL 화면과 같은 공용 로딩(PageLoading)을 쓰고,
 * 제목과 흰 카드 자리를 미리 그려 두어 내 정보가 도착해도 화면이 튀지 않게 한다.
 */
export function MypageLoading() {
  return <section className={styles.page} aria-labelledby="mypage-loading-title">
    <h1 id="mypage-loading-title">마이페이지</h1>
    <div className={[styles.card, styles.loadingCard].join(' ')}>
      <PageLoading>마이페이지를 불러오는 중…</PageLoading>
    </div>
  </section>;
}
