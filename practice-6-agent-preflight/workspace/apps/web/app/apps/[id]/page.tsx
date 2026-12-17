export default async function AppPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <h1>صفحهٔ برنامهٔ {id}</h1>;
}
