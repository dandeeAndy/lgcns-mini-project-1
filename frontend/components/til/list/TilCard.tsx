import { TilCard as Card } from '../../common/TilCard';
import type { TilListItem } from '../types';


export function TilCard({ post }: { post: TilListItem }) {
  return <Card {...post} href={`/tils/${post.id}`} compact />;
}
