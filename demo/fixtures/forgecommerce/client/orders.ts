export async function createOrder(sku: string, quantity: number) {
  return fetch('/orders', { method: 'POST', body: JSON.stringify({ sku, quantity }) })
}

