import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import Navbar from './Navbar.tsx'

function renderAt(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Navbar />
    </MemoryRouter>,
  )
}

function CurrentUrl() {
  const location = useLocation()
  return <p data-testid="url">{location.pathname + location.search}</p>
}

function renderWithUrl(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Navbar />
      <Routes>
        <Route path="*" element={<CurrentUrl />} />
      </Routes>
    </MemoryRouter>,
  )
}

describe('Navbar', () => {
  it('links to every screen', () => {
    renderAt('/listings')
    expect(screen.getByRole('link', { name: 'Onward' })).toHaveAttribute('href', '/listings')
    expect(screen.getByRole('link', { name: 'Sell' })).toHaveAttribute('href', '/sell')
    expect(screen.getByRole('link', { name: 'My Listings' })).toHaveAttribute('href', '/my-listings')
    expect(screen.getByRole('link', { name: 'Messages' })).toHaveAttribute('href', '/messages')
    expect(screen.getByRole('link', { name: 'Orders' })).toHaveAttribute('href', '/orders')
    expect(screen.getByRole('link', { name: 'Profile' })).toHaveAttribute('href', '/profile')
    expect(screen.getByRole('link', { name: 'Login' })).toHaveAttribute('href', '/login')
  })

  it('marks the link for the current page as active', () => {
    renderAt('/orders')
    expect(screen.getByRole('link', { name: 'Orders' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('link', { name: 'Messages' })).not.toHaveAttribute('aria-current', 'page')
  })

  it('searches listings when the search form is submitted', () => {
    renderWithUrl('/messages')
    fireEvent.change(screen.getByRole('searchbox', { name: 'Search listings' }), {
      target: { value: '  red couch ' },
    })
    fireEvent.submit(screen.getByRole('search'))
    expect(screen.getByTestId('url')).toHaveTextContent('/listings?q=red%20couch')
  })

  it('goes back to all listings when the search is blank', () => {
    renderWithUrl('/listings?q=lamp')
    fireEvent.change(screen.getByRole('searchbox', { name: 'Search listings' }), {
      target: { value: '   ' },
    })
    fireEvent.submit(screen.getByRole('search'))
    expect(screen.getByTestId('url').textContent).toBe('/listings')
  })

  it('fills the search box from the current search', () => {
    renderWithUrl('/listings?q=lamp')
    expect(screen.getByRole('searchbox', { name: 'Search listings' })).toHaveValue('lamp')
  })
})
