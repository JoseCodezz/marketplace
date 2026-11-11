import { afterEach, describe, expect, it, vi } from 'vitest'
import { getListings } from './api.ts'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('getListings', () => {
  it('returns the listings parsed from the backend response', async () => {
    const data = [{ listing_id: 1 }]
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => data })
    vi.stubGlobal('fetch', fetchMock)
    await expect(getListings()).resolves.toEqual(data)
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/api/listings'))
  })

  it('rejects when the backend returns an error status', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, status: 500, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)
    await expect(getListings()).rejects.toThrow()
  })
})
