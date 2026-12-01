import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { login } from '../api'
import LoginPage from './LoginPage'

vi.mock('../api', () => ({ login: vi.fn() }))
const mockLogin = vi.mocked(login)

function submitLogin() {
  render(<MemoryRouter><LoginPage /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'test@example.com' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'test-password' } })
  fireEvent.submit(screen.getByRole('button', { name: 'Log in' }).closest('form')!)
}

beforeEach(() => {
  mockLogin.mockReset()
})

describe('LoginPage', () => {
  it('shows the returned first name and a link to browse listings', async () => {
    mockLogin.mockResolvedValue({ first_name: 'Test', last_name: "Test_Last", user_id: 9, email: "jpZ@uconn.edu" })
    submitLogin()
    expect(screen.getByRole('button', { name: 'Checking…' })).toBeDisabled()
    expect(await screen.findByRole('status')).toHaveTextContent('Welcome, Test.')
    expect(screen.getByRole('link', { name: 'Browse listings' })).toHaveAttribute('href', '/listings')
  })

  it.each([
    [new Error('Invalid email or password.'), 'Invalid email or password.'],
    [new TypeError('Failed to fetch'), 'Could not reach the backend. Try again.'],
  ])('shows the error and enables another attempt', async (error, message) => {
    mockLogin.mockRejectedValue(error)
    submitLogin()
    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(screen.getByRole('button', { name: 'Log in' })).toBeEnabled()
  })
})
