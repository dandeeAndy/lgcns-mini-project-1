import { TilCard } from '../../common/TilCard';
import type { TilListItem as TilListItemData } from '../types';

export function TilListItem({ post }: { post: TilListItemData }) {
  return <TilCard {...post} href={`/tils/${post.id}`} compact />;
}
