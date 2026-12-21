import { TilDetail } from '../../../components/til/detail/TilDetail';

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <TilDetail key={id} id={Number(id)}/>;
}
