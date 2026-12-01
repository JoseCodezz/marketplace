import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ListingDetail from './ListingDetail.tsx'
import { fetchListing, type Listing } from './listingApi.ts'

vi.mock('./listingApi.ts', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./listingApi.ts')>()),
  fetchListing: vi.fn(),
}))
const mockedFetchListing = vi.mocked(fetchListing)

const listing: Listing = {
  listing_id: 1,
  seller_id: 3,
  title: 'Red Couch',
  description: 'Red three seat couch',
  price: 89,
  category: 'furniture',
  condition: 'used',
  status: 'available',
  images: ['/images/red_couch.jpg', '/images/broken.jpg'],
  tags: ['red'],
}

function renderDetail() {
  render(
    <MemoryRouter initialEntries={['/listings/1']}>
      <Routes>
        <Route path="/listings/:id" element={<ListingDetail />} />
      </Routes>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  mockedFetchListing.mockReset()
})

describe('ListingDetail images', () => {
  it('shows every image for the listing', async () => {
    mockedFetchListing.mockResolvedValue(listing)
    renderDetail()
    expect(await screen.findAllByAltText('Red Couch')).toHaveLength(2)
  })

  it('hides an image that fails to load', async () => {
    mockedFetchListing.mockResolvedValue(listing)
    renderDetail()
    const [, broken] = await screen.findAllByAltText('Red Couch')
    fireEvent.error(broken)
    expect(screen.getAllByAltText('Red Couch')).toHaveLength(1)
    expect(screen.getByAltText('Red Couch')).toHaveAttribute('src', '/images/red_couch.jpg')
  })

  it('shows the No photos box when no image loads', async () => {
    mockedFetchListing.mockResolvedValue({ ...listing, images: ['/images/broken.jpg'] })
    renderDetail()
    fireEvent.error(await screen.findByAltText('Red Couch'))
    expect(screen.getByText('No photos')).toBeInTheDocument()
  })
})
