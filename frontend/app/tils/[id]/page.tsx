import { TilDetail } from '../../../components/til/TilDetail';

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <TilDetail id={Number(id)}/>;
}
