import { act, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import { apiRequest, logout } from './api'
import { AuthProvider, ProtectedRoute } from './auth'
import Navbar from './components/Navbar'
vi.mock('./api', () => ({ apiRequest: vi.fn(), login: vi.fn(), logout: vi.fn() }))
const user = { user_id: 1, first_name: 'Rohan', last_name: 'Sinha', email: 'rs@example.com' }
beforeEach(() => vi.resetAllMocks())
function renderProtected() {
  render(<MemoryRouter initialEntries={['/orders']}><AuthProvider><Navbar /><Routes>
    <Route element={<ProtectedRoute />}><Route path="/orders" element={<h1>Private orders</h1>} /></Route>
    <Route path="/login" element={<h1>Login destination</h1>} />
  </Routes></AuthProvider></MemoryRouter>)
}
it('waits for session verification before rendering protected content', async () => {
  let resolve!: (value: typeof user) => void
  vi.mocked(apiRequest).mockReturnValue(new Promise(r => { resolve = r }))
  renderProtected()
  expect(screen.queryByText('Private orders')).not.toBeInTheDocument()
  await act(async () => resolve(user))
  expect(await screen.findByText('Private orders')).toBeInTheDocument()
  expect(screen.getByText('Welcome, Rohan')).toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Login' })).not.toBeInTheDocument()
})
it('logs out on the server and removes protected content', async () => {
  vi.mocked(apiRequest).mockResolvedValue(user)
  vi.mocked(logout).mockResolvedValue(undefined)
  renderProtected()
  fireEvent.click(await screen.findByRole('button', { name: 'Log out' }))
  expect(await screen.findByText('Login destination')).toBeInTheDocument()
  expect(logout).toHaveBeenCalledOnce()
  expect(screen.queryByText('Private orders')).not.toBeInTheDocument()
})
it('revokes access when an API request reports an expired session', async () => {
  vi.mocked(apiRequest).mockResolvedValue(user)
  renderProtected()
  await screen.findByText('Private orders')
  act(() => window.dispatchEvent(new Event('auth:expired')))
  expect(await screen.findByText('Login destination')).toBeInTheDocument()
  expect(screen.queryByText('Private orders')).not.toBeInTheDocument()
})
it('reports logout failure while clearing local authentication', async () => {
  vi.mocked(apiRequest).mockResolvedValue(user)
  vi.mocked(logout).mockRejectedValue(new Error('Offline'))
  renderProtected()
  fireEvent.click(await screen.findByRole('button', { name: 'Log out' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Could not confirm logout')
  expect(screen.queryByText('Private orders')).not.toBeInTheDocument()
})
