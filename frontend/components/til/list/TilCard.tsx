import Link from 'next/link';
import { CategoryBadge } from '../../common/CategoryBadge';
import type { TilListItem } from '../types';
import styles from '../til.module.css';

export function TilCard({ post }: { post: TilListItem }) {
  return <Link className={styles.card} href={`/tils/${post.id}`}>
    <div className={styles.cardContent}>
      <div className={styles.cardMeta}>
        <CategoryBadge name={post.categoryName} compact />
        <time dateTime={post.studyDate}>{post.studyDate}</time>
      </div>
      <h2>{post.title}</h2>
      <p>{post.preview}</p>
    </div>
    <span className={styles.index} data-indexed={post.indexed}>{post.indexed ? '반영 완료' : '튜터 반영 중'}</span>
  </Link>;
}
