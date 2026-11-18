import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ListingsPage from './ListingsPage.tsx'
import { getListings } from '../api.ts'
import type { Listing } from '../types.ts'

vi.mock('../api.ts', () => ({ getListings: vi.fn() }))
const mockedGetListings = vi.mocked(getListings)

const listing: Listing = {
  listing_id: 1,
  seller_id: 3,
  title: 'Red Couch',
  description: 'Red three seat couch',
  price: 89,
  category: 'furniture',
  condition: 'used',
  tags: ['red', 'furniture'],
  status: 'available',
  images: [],
}

function renderPage(path = '/listings') {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/listings" element={<ListingsPage />} />
        <Route path="/listings/:id" element={<p>Detail page</p>} />
      </Routes>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  mockedGetListings.mockReset()
})

describe('ListingsPage', () => {
  it('shows a loading message before listings arrive', () => {
    mockedGetListings.mockReturnValue(new Promise(() => {}))
    renderPage()
    expect(screen.getByText(/loading listings/i)).toBeInTheDocument()
  })

  it('shows a card for each listing from the backend', async () => {
    mockedGetListings.mockResolvedValue([
      listing,
      { ...listing, listing_id: 2, title: 'Desk Lamp' },
    ])
    renderPage()
    expect(await screen.findByText('Red Couch')).toBeInTheDocument()
    expect(screen.getByText('Desk Lamp')).toBeInTheDocument()
  })

  it('shows an error message when the request fails', async () => {
    mockedGetListings.mockRejectedValue(new Error('Failed to load listings (500)'))
    renderPage()
    expect(await screen.findByRole('alert')).toHaveTextContent('Failed to load listings (500)')
  })

  it('shows an empty message when there are no listings', async () => {
    mockedGetListings.mockResolvedValue([])
    renderPage()
    expect(await screen.findByText(/no listings yet/i)).toBeInTheDocument()
  })

  it('loads every listing when there is no search', async () => {
    mockedGetListings.mockResolvedValue([listing])
    renderPage()
    await screen.findByText('Red Couch')
    expect(mockedGetListings).toHaveBeenCalledWith('')
  })

  it('passes the search from the URL to the API', async () => {
    mockedGetListings.mockResolvedValue([listing])
    renderPage('/listings?q=couch')
    await screen.findByText('Red Couch')
    expect(mockedGetListings).toHaveBeenCalledWith('couch')
  })

  it('says when no listings match the search', async () => {
    mockedGetListings.mockResolvedValue([])
    renderPage('/listings?q=zzz')
    expect(await screen.findByText('No listings match "zzz".')).toBeInTheDocument()
  })

  it('goes to the detail page when a card is clicked', async () => {
    mockedGetListings.mockResolvedValue([listing])
    renderPage()
    fireEvent.click(await screen.findByText('Red Couch'))
    expect(screen.getByText('Detail page')).toBeInTheDocument()
  })
})