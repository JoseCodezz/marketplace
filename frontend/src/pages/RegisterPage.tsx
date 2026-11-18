import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { register } from '../api'

export default function RegisterPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending) return
    const form = new FormData(event.currentTarget)
    const password = String(form.get('password'))
    if (password !== form.get('confirm')) { setError('Passwords do not match.'); return }
    const first_name = String(form.get('first_name')).trim()
    const last_name = String(form.get('last_name')).trim()
    if (!first_name || !last_name) { setError('Enter your first and last name.'); return }
    setError('')
    setPending(true)
    try {
      await register({ first_name, last_name, email: String(form.get('email')).trim(), password })
      navigate('/login', { replace: true, state: { registered: true, from: location.state?.from } })
    } catch (cause) { setError((cause as Error).message) }
    finally { setPending(false) }
  }
  return <main className="container py-5"><section className="card login-panel mx-auto"><div className="card-body p-4">
    <h1 className="h4 mb-3">Create an Onward account</h1>
    <form onSubmit={submit}>
      <label className="form-label" htmlFor="register-first">First name</label>
      <input className="form-control mb-3" id="register-first" name="first_name" autoComplete="given-name" required />
      <label className="form-label" htmlFor="register-last">Last name</label>
      <input className="form-control mb-3" id="register-last" name="last_name" autoComplete="family-name" required />
      <label className="form-label" htmlFor="register-email">Email</label>
      <input className="form-control mb-3" id="register-email" name="email" type="email" autoComplete="email" required />
      <label className="form-label" htmlFor="register-password">Password</label>
      <input className="form-control mb-3" id="register-password" name="password" type="password" autoComplete="new-password" required />
      <label className="form-label" htmlFor="register-confirm">Confirm password</label>
      <input className="form-control mb-3" id="register-confirm" name="confirm" type="password" autoComplete="new-password" required />
      {error && <p className="alert alert-danger" role="alert">{error}</p>}
      <button className="btn btn-primary" disabled={pending}>{pending ? 'Creating account…' : 'Register'}</button>
    </form>
    <p className="mt-3 mb-0">Already have an account? <Link to="/login" state={location.state}>Log in</Link></p>
  </div></section></main>
}
