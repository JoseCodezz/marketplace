import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  createListing,
  deleteListing,
  getMyListings,
  readListingForm,
  updateListing,
  type ListingFormValues,
} from './sellerApi.ts'

const form: ListingFormValues = {
  title: '  Desk chair ',
  description: ' Comfy chair ',
  price: '25',
  category: 'furniture',
  condition: 'used',
  tags: 'Wood, chair, wood, ',
  imageUrl: '',
}

function stubFetch(response: Response) {
  const fetchMock = vi.fn().mockResolvedValue(response)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

function sentRequest(fetchMock: ReturnType<typeof vi.fn>) {
  const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit]
  return { url, options, headers: new Headers(options.headers) }
}

beforeEach(() => {
  localStorage.setItem('onward_session', JSON.stringify({ user: { user_id: 3 }, token: 'abc' }))
})

afterEach(() => {
  localStorage.clear()
  vi.unstubAllGlobals()
})

describe('readListingForm', () => {
  it('trims the fields and cleans up the tags', () => {
    expect(readListingForm(form)).toEqual({
      input: {
        title: 'Desk chair',
        description: 'Comfy chair',
        price: 25,
        category: 'furniture',
        condition: 'used',
        tags: ['wood', 'chair'],
      },
      error: '',
    })
  })

  it('requires a title, description, and category', () => {
    const { input, error } = readListingForm({ ...form, title: '   ' })
    expect(input).toBeNull()
    expect(error).toMatch(/required/i)
  })

  it.each(['', '-1', 'free'])('rejects the price %j', (price) => {
    const { input, error } = readListingForm({ ...form, price })
    expect(input).toBeNull()
    expect(error).toMatch(/price/i)
  })

  it('rounds the price to cents and defaults the condition', () => {
    const { input } = readListingForm({ ...form, price: '19.999', condition: '' })
    expect(input?.price).toBe(20)
    expect(input?.condition).toBe('used')
  })
})

describe('listing requests', () => {
  it('creates a listing with the login token and no seller_id', async () => {
    const fetchMock = stubFetch(Response.json({ listing_id: 5 }, { status: 201 }))
    const { input } = readListingForm(form)
    await expect(createListing(input!)).resolves.toEqual({ listing_id: 5 })
    const { url, options, headers } = sentRequest(fetchMock)
    expect(url).toMatch(/\/api\/listings$/)
    expect(options.method).toBe('POST')
    expect(headers.get('Authorization')).toBe('Bearer abc')
    expect(JSON.parse(String(options.body))).not.toHaveProperty('seller_id')
  })

  it('loads only my listings', async () => {
    const fetchMock = stubFetch(Response.json([]))
    await expect(getMyListings()).resolves.toEqual([])
    const { url, headers } = sentRequest(fetchMock)
    expect(url).toMatch(/\/api\/listings\?seller=me$/)
    expect(headers.get('Authorization')).toBe('Bearer abc')
  })

  it('sends edits with PATCH', async () => {
    const fetchMock = stubFetch(Response.json({ listing_id: 1, status: 'sold' }))
    await updateListing(1, { status: 'sold' })
    const { url, options } = sentRequest(fetchMock)
    expect(url).toMatch(/\/api\/listings\/1$/)
    expect(options.method).toBe('PATCH')
    expect(JSON.parse(String(options.body))).toEqual({ status: 'sold' })
  })

  it.each([
    [401, /log in again/i],
    [403, /only change your own listings/i],
    [409, /already has an order/i],
  ])('explains an HTTP %i when editing', async (status, message) => {
    stubFetch(new Response(null, { status }))
    await expect(updateListing(1, { price: 5 })).rejects.toThrow(message)
  })

  it('suggests marking sold when a listing cannot be deleted', async () => {
    stubFetch(new Response(null, { status: 409 }))
    await expect(deleteListing(1)).rejects.toThrow(/mark it as sold/i)
  })

  it('uses the backend error message for other failures', async () => {
    stubFetch(Response.json({ error: 'Price must be a nonnegative number' }, { status: 400 }))
    await expect(updateListing(1, { price: -1 })).rejects.toThrow('Price must be a nonnegative number')
  })
})
