import { describe, expect, it, vi } from 'vitest'
import { API_URL } from '../api'
import { fetchListing, formatPrice } from './listingApi'

function fakeFetch(status: number, body: unknown) {
  return vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  }) as unknown as typeof fetch
}

describe('fetchListing', () => {
  it('returns the listing when the API responds 200', async () => {
    const listing = { listing_id: 1, title: 'Red Couch' }
    const fetchFn = fakeFetch(200, listing)
    const result = await fetchListing('1', fetchFn)
    expect(result).toEqual(listing)
    expect(fetchFn).toHaveBeenCalledWith(`${API_URL}/api/listings/1`)
  })

  it('returns null when the listing does not exist', async () => {
    const result = await fetchListing('999', fakeFetch(404, { error: 'not found' }))
    expect(result).toBeNull()
  })

  it('throws when the server errors', async () => {
    await expect(fetchListing('1', fakeFetch(500, {}))).rejects.toThrow('500')
  })
})

describe('formatPrice', () => {
  it('formats whole numbers with two decimals', () => {
    expect(formatPrice(89)).toBe('$89.00')
  })

  it('formats cents correctly', () => {
    expect(formatPrice(12.5)).toBe('$12.50')
  })

  it('formats zero', () => {
    expect(formatPrice(0)).toBe('$0.00')
  })
})
