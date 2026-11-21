import { afterEach, describe, expect, it, vi } from 'vitest'
import { getListings, login } from './api.ts'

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

  it('adds the search term to the URL', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => [] })
    vi.stubGlobal('fetch', fetchMock)
    await getListings('red couch')
    expect(fetchMock).toHaveBeenCalledWith(expect.stringMatching(/\/api\/listings\?q=red%20couch$/))
  })

  it('leaves out q when the search is blank', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => [] })
    vi.stubGlobal('fetch', fetchMock)
    await getListings('   ')
    expect(fetchMock).toHaveBeenCalledWith(expect.stringMatching(/\/api\/listings$/))
  })

  it('rejects when the backend returns an error status', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, status: 500, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)
    await expect(getListings()).rejects.toThrow()
  })
})


describe('login', () => {
  it('posts JSON credentials and accepts the login response', async () => {
    const user = { first_name: 'Test', token: 'test-token' }
    const fetchMock = vi.fn().mockResolvedValue(Response.json(user))
    vi.stubGlobal('fetch', fetchMock)

    await expect(login('test@example.com', 'test-password')).resolves.toBeUndefined()
    expect(fetchMock).toHaveBeenCalledWith(expect.stringMatching(/\/api\/auth\/login$/), {
      method: 'POST',
      headers: expect.any(Headers),
      credentials: 'omit',
      body: JSON.stringify({ email: 'test@example.com', password: 'test-password' }),
    })
  })

  it.each([
    [400, 'Enter a valid email and password.'],
    [401, 'Invalid email or password.'],
    [500, 'Login is unavailable. Try again.'],
  ])('handles HTTP %i', async (status, message) => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status })))
    await expect(login('test@example.com', 'test-password')).rejects.toThrow(message)
  })
})
