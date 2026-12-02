import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import App from './App.tsx'

vi.mock('./api.ts', () => ({ getListings: vi.fn().mockResolvedValue([]),
                             getCurrentUser: vi.fn().mockReturnValue(null),
                             
 }))

function renderAt(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

describe('App routing', () => {
  it('redirects / to the listings page', async () => {
    renderAt('/')
    expect(await screen.findByText(/no listings yet/i)).toBeInTheDocument()
  })

  it('shows the navbar on every page', () => {
    renderAt('/profile')
    expect(screen.getByRole('navigation')).toBeInTheDocument()
  })

  it.each(['Orders', 'Profile'])('shows the %s placeholder page', (title) => {
    renderAt(`/${title.toLowerCase()}`)
    expect(screen.getByRole('heading', { name: title })).toBeInTheDocument()
  })

  it('sends logged-out users from /messages to the login page', () => {
    renderAt('/messages')
    expect(screen.getByRole('heading', {name: 'Log in to Onward'})).toBeInTheDocument()
  })
  it('shows the not found page for an unknown URL', () => {
    renderAt('/does-not-exist')
    expect(screen.getByText(/not found/i)).toBeInTheDocument()
  })
})