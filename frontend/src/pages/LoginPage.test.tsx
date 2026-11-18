import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiRequest, login } from '../api'
import { AuthProvider } from '../auth'
import LoginPage from './LoginPage'

vi.mock('../api', async (importOriginal) => ({ ...await importOriginal<typeof import('../api')>(), apiRequest: vi.fn(), login: vi.fn(), logout: vi.fn() }))
const user = { user_id: 1, first_name: 'Test', last_name: 'User', email: 'test@example.com' }

async function submitLogin() {
  render(<MemoryRouter initialEntries={[{ pathname: '/login', state: { from: '/orders?status=open' } }]}><AuthProvider><Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route path="/orders" element={<h1>My orders</h1>} />
  </Routes></AuthProvider></MemoryRouter>)
  fireEvent.change(await screen.findByLabelText('Email'), { target: { value: 'test@example.com' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'test-password' } })
  fireEvent.submit(screen.getByRole('button', { name: 'Log in' }).closest('form')!)
}

beforeEach(() => {
  vi.resetAllMocks()
  vi.mocked(apiRequest).mockRejectedValueOnce(new Error('No session')).mockResolvedValue(user)
})

describe('LoginPage', () => {
  it('verifies the new session and returns to the protected destination', async () => {
    vi.mocked(login).mockResolvedValue(undefined)
    await submitLogin()
    expect(await screen.findByRole('heading', { name: 'My orders' })).toBeInTheDocument()
    expect(login).toHaveBeenCalledWith('test@example.com', 'test-password')
    expect(apiRequest).toHaveBeenLastCalledWith('/api/auth/me')
  })
  it('shows rejected credentials and permits another attempt', async () => {
    vi.mocked(login).mockRejectedValue(new Error('Invalid email or password.'))
    await submitLogin()
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.')
    expect(screen.getByRole('button', { name: 'Log in' })).toBeEnabled()
  })
  it('does not authenticate when the backend cannot verify a session', async () => {
    vi.mocked(login).mockResolvedValue(undefined)
    vi.mocked(apiRequest).mockReset().mockRejectedValue(new Error('Session unavailable.'))
    await submitLogin()
    expect(await screen.findByRole('alert')).toHaveTextContent('Session unavailable.')
    expect(screen.queryByRole('heading', { name: 'My orders' })).not.toBeInTheDocument()
  })
})
