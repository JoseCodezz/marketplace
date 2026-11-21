import { afterEach, expect, it, vi } from 'vitest'
import { apiRequest, login, logout, register } from './api'
afterEach(() => { sessionStorage.clear(); vi.unstubAllGlobals() })
it('persists the issued token and attaches it to authenticated requests', async () => {
  const fetchMock = vi.fn().mockResolvedValueOnce(Response.json({ token: 'session-token' })).mockResolvedValueOnce(Response.json({ user_id: 1 }))
  vi.stubGlobal('fetch', fetchMock)
  await login('rs@example.com', 'password')
  await apiRequest('/api/auth/me')
  const options = fetchMock.mock.calls[1][1]
  expect(options.headers.get('Authorization')).toBe('Bearer session-token')
  expect(options.credentials).toBe('omit')
})
it('clears expired tokens and notifies the auth provider', async () => {
  sessionStorage.setItem('onward.session', 'expired')
  const listener = vi.fn()
  window.addEventListener('auth:expired', listener)
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 401 })))
  await expect(apiRequest('/api/auth/me')).rejects.toThrow('session has expired')
  expect(sessionStorage.getItem('onward.session')).toBeNull()
  expect(listener).toHaveBeenCalledOnce()
  window.removeEventListener('auth:expired', listener)
})
it('clears local tokens even if server logout fails', async () => {
  sessionStorage.setItem('onward.session', 'session-token')
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Offline')))
  await expect(logout()).rejects.toThrow('Could not reach the backend')
  expect(sessionStorage.getItem('onward.session')).toBeNull()
})
it('maps duplicate registration responses to an actionable message', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 409 })))
  await expect(register({ first_name: 'Rohan', last_name: 'Sinha', email: 'rs@example.com', password: 'password' })).rejects.toThrow('already exists')
})

it('rejects successful login responses that do not issue a token', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ first_name: 'Test' })))
  await expect(login('rs@example.com', 'password')).rejects.toThrow('Login is temporarily unavailable')
  expect(sessionStorage.getItem('onward.session')).toBeNull()
})
it('reports blocked browser storage instead of claiming login succeeded', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ token: 'new-token' })))
  const storage = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
    throw new DOMException('Storage blocked', 'SecurityError')
  })
  try {
    await expect(login('rs@example.com', 'password')).rejects.toThrow('Allow browser storage')
  } finally { storage.mockRestore() }
})
