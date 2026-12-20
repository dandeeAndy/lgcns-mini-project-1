import Link from 'next/link';
import ReactMarkdown from 'react-markdown';
import { CategoryBadge } from './CategoryBadge';
import styles from './styles/til.module.css';

export function IndexStatus({ indexed }: { indexed: boolean }) {
  return <span className={styles.index} data-indexed={indexed}>
    {indexed ? '반영 완료' : '튜터 반영 중'}
  </span>;
}

export interface TilCardProps {
  href: string;
  title: string;
  categoryName: string;
  studyDate: string;
  preview: string;
  indexed: boolean;
  compact?: boolean;
}

export function TilCard({ href, categoryName, studyDate, title, preview, indexed, compact }: TilCardProps) {
  return (
    <Link className={styles.card} href={href} data-compact={!!compact}>
      <div className={styles.cardContent}>
        <div className={styles.cardMeta}>
          <CategoryBadge name={categoryName} compact={compact} />
          <time dateTime={studyDate}>{studyDate}</time>
        </div>
        <h2>{title}</h2>
        <p>
          <ReactMarkdown
            skipHtml
            unwrapDisallowed
            allowedElements={['img', 'br']}
            components={{ img: ({ alt }) => alt ?? '', br: () => ' ' }}
          >
            {/* 목록 API가 줄바꿈을 공백으로 합쳐 중간 제목도 한 줄로 전달한다. */}
            {preview.replace(/(^|\s)#{1,6}\s+/g, '$1').replace(/(^|\s)(?:-\s+)?\[[ xX]?\](?=\s|$)/g, '$1')}
          </ReactMarkdown>
        </p>
      </div>
      <IndexStatus indexed={indexed} />
    </Link>
  );
}
