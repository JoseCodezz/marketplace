import { useEffect, useState, type ReactNode } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { ApiError, apiRequest, login, logout, type User } from './api'

import { AuthContext, useAuth } from './auth-context'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    apiRequest<User>('/api/auth/me', { signal: controller.signal }).then((current) => { if (!controller.signal.aborted) setUser(current) }).catch(() => {
      // A failed session check must never grant access to protected screens.
      if (!controller.signal.aborted) setUser(null)
    }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    const expired = () => setUser(null)
    window.addEventListener('auth:expired', expired)
    return () => {
      controller.abort()
      window.removeEventListener('auth:expired', expired)
    }
  }, [])

  async function signIn(email: string, password: string) {
    setError('')
    await login(email, password)
    // Validate the server session, rather than trusting a cached public user.
    try {
      const currentUser = await apiRequest<User>('/api/auth/me')
      setUser(currentUser)
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 404) {
        throw new Error('Login is temporarily unavailable. Please try again later.', { cause })
      }
      throw cause
    }
  }

  async function signOut() {
    setError('')
    try {
      await logout()
    } catch {
      setError('Could not confirm logout with the server. The server session may still be active.')
    } finally {
      setUser(null)
    }
  }

  return <AuthContext.Provider value={{ user, loading, error, signIn, signOut }}>{children}</AuthContext.Provider>
}

export function ProtectedRoute() {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <main className="container py-5" role="status">Checking your session…</main>
  return user ? <Outlet /> : <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
}
