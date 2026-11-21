import type { Listing } from './types'

export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5001').replace(/\/+$/, '')
export interface User {
  user_id: number
  first_name: string
  last_name: string
  email: string
}
export interface Registration {
  first_name: string
  last_name: string
  email: string
  password: string
}

const TOKEN_KEY = 'onward.session'
function readToken() {
  try { return sessionStorage.getItem(TOKEN_KEY) } catch { return null }
}
function saveToken(token: string | null) {
  try {
    if (token) sessionStorage.setItem(TOKEN_KEY, token)
    else sessionStorage.removeItem(TOKEN_KEY)
  } catch (cause) {
    if (token) throw new Error('Allow browser storage to stay logged in, then try again.', { cause })
  }
}
export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const token = readToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers, credentials: 'omit' })
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause
    throw new Error('Could not reach the backend. Try again.', { cause })
  }
  if (!response.ok) {
    if (response.status === 401) {
      saveToken(null)
      window.dispatchEvent(new Event('auth:expired'))
    }
    const fallback = response.status === 401 ? 'Your session has expired. Please log in.' : 'Request failed. Try again.'
    const data = await response.json().catch(() => null)
    throw new ApiError(typeof data?.error === 'string' ? data.error : fallback, response.status)
  }
  return response.status === 204 ? undefined as T : response.json()
}

export async function getListings(search = ''): Promise<Listing[]> {
  const query = search.trim()
  // Public browsing does not require an authenticated session.
  const res = await fetch(`${API_URL}/api/listings${query ? `?q=${encodeURIComponent(query)}` : ''}`)
  if (!res.ok) throw new Error(`Failed to load listings (${res.status})`)
  return res.json()
}

export async function login(email: string, password: string): Promise<void> {
  saveToken(null)
  try {
    const data = await apiRequest<{ token?: string }>('/api/auth/login', {
      method: 'POST', body: JSON.stringify({ email, password }),
    })
    if (typeof data.token !== 'string' || !data.token.trim()) {
      throw new Error('Login is temporarily unavailable. Please try again later.')
    }
    saveToken(data.token)
  } catch (cause) {
    if (cause instanceof ApiError) {
      if (cause.status === 401) throw new Error('Invalid email or password.', { cause })
      if (cause.status === 400) throw new Error('Enter a valid email and password.', { cause })
      throw new Error('Login is unavailable. Try again.', { cause })
    }
    throw cause
  }
}

export async function register(data: Registration): Promise<User> {
  try {
    return await apiRequest<User>('/api/auth/register', { method: 'POST', body: JSON.stringify(data) })
  } catch (cause) {
    if (cause instanceof ApiError && cause.status === 409) throw new Error('An account with this email already exists.', { cause })
    throw cause
  }
}

export async function logout(): Promise<void> {
  try { await apiRequest('/api/auth/logout', { method: 'POST' }) }
  finally { saveToken(null) }
}
