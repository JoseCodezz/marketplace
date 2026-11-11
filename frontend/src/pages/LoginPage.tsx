import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { login } from '../api'

export default function LoginPage() {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [firstName, setFirstName] = useState<string | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending) return
    const form = new FormData(event.currentTarget)
    setError('')
    setPending(true)

    try {
      const user = await login(String(form.get('email')).trim(), String(form.get('password')))
      setFirstName(user.first_name)
    } catch (cause) {
      setError(cause instanceof TypeError ? 'Could not reach the backend. Try again.' : (cause as Error).message)
    } finally {
      setPending(false)
    }
  }

  return (
    <main className="container py-5">
      <section className="card login-panel mx-auto">
        <div className="card-body p-4">
          <h1 className="h4 mb-3">Log in to Onward</h1>
          {firstName === null ? (
            <form onSubmit={submit}>
              <label className="form-label" htmlFor="login-email">Email</label>
              <input className="form-control mb-3" id="login-email" name="email" type="email" autoComplete="username" required />
              <label className="form-label" htmlFor="login-password">Password</label>
              <input className="form-control mb-3" id="login-password" name="password" type="password" autoComplete="current-password" required />
              {error && <p className="alert alert-danger" role="alert">{error}</p>}
              <button className="btn btn-primary" type="submit" disabled={pending}>
                {pending ? 'Checking…' : 'Log in'}
              </button>
            </form>
          ) : (
            <>
              <p role="status">Credentials verified. Welcome, {firstName}.</p>
              <Link className="btn btn-primary" to="/listings">Browse listings</Link>
            </>
          )}
        </div>
      </section>
    </main>
  )
}
