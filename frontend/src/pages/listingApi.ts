export interface Listing {
  listing_id: number
  seller_id: number
  title: string
  description: string
  price: number
  category: string
  condition: string
  status: string
  images: string[]
  tags: string[]
}

export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:5001'

export async function fetchListing(
  id: string,
  fetchFn: typeof fetch = fetch,
): Promise<Listing | null> {
  const response = await fetchFn(`${API_URL}/api/listings/${id}`)
  if (response.status === 404) {
    return null
  }
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`)
  }
  return response.json()
}

export function formatPrice(price: number): string {
  return `$${price.toFixed(2)}`
}