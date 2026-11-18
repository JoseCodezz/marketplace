import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, expect, it, vi } from 'vitest'
import { register } from '../api'
import RegisterPage from './RegisterPage'
vi.mock('../api', () => ({ register: vi.fn() }))
beforeEach(() => vi.resetAllMocks())
function submit(confirm = 'password') {
  render(<MemoryRouter><Routes><Route path="/" element={<RegisterPage />} /><Route path="/login" element={<h1>Login destination</h1>} /></Routes></MemoryRouter>)
  for (const [label, value] of Object.entries({ 'First name': ' Rohan ', 'Last name': ' Sinha ', Email: 'rs@example.com', Password: 'password', 'Confirm password': confirm })) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
  }
  fireEvent.submit(screen.getByRole('button', { name: 'Register' }).closest('form')!)
}
it('registers trimmed fields and sends the user to login', async () => {
  vi.mocked(register).mockResolvedValue({ user_id: 1, first_name: 'Rohan', last_name: 'Sinha', email: 'rs@example.com' })
  submit()
  expect(await screen.findByRole('heading', { name: 'Login destination' })).toBeInTheDocument()
  expect(register).toHaveBeenCalledWith({ first_name: 'Rohan', last_name: 'Sinha', email: 'rs@example.com', password: 'password' })
})
it('rejects mismatched passwords before calling the backend', () => {
  submit('different')
  expect(screen.getByRole('alert')).toHaveTextContent('Passwords do not match.')
  expect(register).not.toHaveBeenCalled()
})
it('shows duplicate email errors and enables retry', async () => {
  vi.mocked(register).mockRejectedValue(new Error('An account with this email already exists.'))
  submit()
  expect(await screen.findByRole('alert')).toHaveTextContent('already exists')
  expect(screen.getByRole('button', { name: 'Register' })).toBeEnabled()
})
