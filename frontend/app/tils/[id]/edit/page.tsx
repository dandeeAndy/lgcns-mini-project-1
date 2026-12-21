import { TilForm } from '../../../../components/til/form/TilForm';

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <TilForm id={Number(id)}/>;
}
