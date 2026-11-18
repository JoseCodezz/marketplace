import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth-context'

export default function LoginPage() {
  const { user, loading, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const from: unknown = location.state?.from
  const destination = typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') && !/^\/(login|register)(\/|\?|$)/.test(from) ? from : '/listings'

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending) return
    const form = new FormData(event.currentTarget)
    setError('')
    setPending(true)
    try {
      await signIn(String(form.get('email')).trim(), String(form.get('password')))
      navigate(destination, { replace: true })
    } catch (cause) {
      setError((cause as Error).message)
    } finally { setPending(false) }
  }

  if (loading) return <main className="container py-5" role="status">Checking your session…</main>
  if (user) return <Navigate to={destination} replace />
  return (
    <main className="container py-5">
      <section className="card login-panel mx-auto">
        <div className="card-body p-4">
          <h1 className="h4 mb-3">Log in to Onward</h1>
          {location.state?.registered && <p role="status">Account created. Please log in.</p>}
          <form onSubmit={submit}>
            <label className="form-label" htmlFor="login-email">Email</label>
            <input className="form-control mb-3" id="login-email" name="email" type="email" autoComplete="username" required />
            <label className="form-label" htmlFor="login-password">Password</label>
            <input className="form-control mb-3" id="login-password" name="password" type="password" autoComplete="current-password" required />
            {error && <p className="alert alert-danger" role="alert">{error}</p>}
            <button className="btn btn-primary" type="submit" disabled={pending}>{pending ? 'Checking…' : 'Log in'}</button>
          </form>
          <p className="mt-3 mb-0">New to Onward? <Link to="/register" state={{ from: destination }}>Create an account</Link></p>
        </div>
      </section>
    </main>
  )
}
