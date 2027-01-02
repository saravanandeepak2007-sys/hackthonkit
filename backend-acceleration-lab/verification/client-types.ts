import { createClient, ItemOutput } from './generated/client';

// Compiled but never executed: negative cases must remain type errors.
export async function typeContract(client: ReturnType<typeof createClient>) {
  const created: ItemOutput = await client.createItem({ body: { name: 'typed' } });
  await client.getItem({ item_id: created.id });
  // @ts-expect-error name is required by the OpenAPI contract
  await client.createItem({ body: { done: true } });
  // @ts-expect-error path identifier is numeric
  await client.getItem({ item_id: 'bad-id' });
  // @ts-expect-error a boolean is not a query string
  await client.listItems({ q: true });
}
