import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import MyListingsPage from './MyListingsPage.tsx'
import { getCurrentUser } from '../api.ts'
import { deleteListing, getMyListings, updateListing } from '../sellerApi.ts'
import type { Listing } from '../types.ts'

vi.mock('../api.ts', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../api.ts')>()),
  getCurrentUser: vi.fn(),
}))
vi.mock('../sellerApi.ts', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../sellerApi.ts')>()),
  getMyListings: vi.fn(),
  deleteListing: vi.fn(),
  updateListing: vi.fn(),
}))

const mockedUser = vi.mocked(getCurrentUser)
const mockedGetMine = vi.mocked(getMyListings)
const mockedDelete = vi.mocked(deleteListing)
const mockedUpdate = vi.mocked(updateListing)

const couch: Listing = {
  listing_id: 1,
  seller_id: 3,
  title: 'Red Couch',
  description: 'Red three seat couch',
  price: 89,
  category: 'furniture',
  condition: 'used',
  status: 'available',
  images: [],
  tags: ['red'],
}

function renderPage() {
  render(
    <MemoryRouter>
      <MyListingsPage />
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.resetAllMocks()
  mockedUser.mockReturnValue({ user_id: 3, first_name: 'amareen', last_name: 'singh', email: 'as@uconn.edu' })
})

describe('MyListingsPage', () => {
  it('asks you to log in first', () => {
    mockedUser.mockReturnValue(null)
    renderPage()
    expect(screen.getByText(/need to log in to see your listings/i)).toBeInTheDocument()
    expect(mockedGetMine).not.toHaveBeenCalled()
  })

  it('shows your listings with edit links', async () => {
    mockedGetMine.mockResolvedValue([couch])
    renderPage()
    expect(await screen.findByText('Red Couch')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Edit Red Couch' })).toHaveAttribute('href', '/my-listings/1/edit')
  })

  it('points you to the Sell page when you have no listings', async () => {
    mockedGetMine.mockResolvedValue([])
    renderPage()
    expect(await screen.findByText(/haven't listed anything yet/i)).toBeInTheDocument()
  })

  it('shows an error when your listings fail to load', async () => {
    mockedGetMine.mockRejectedValue(new Error('Please log in again to see your listings.'))
    renderPage()
    expect(await screen.findByRole('alert')).toHaveTextContent('Please log in again')
  })

  it('asks before deleting, then removes the listing', async () => {
    mockedGetMine.mockResolvedValue([couch])
    mockedDelete.mockResolvedValue(undefined)
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Delete Red Couch' }))
    expect(mockedDelete).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: 'Confirm deleting Red Couch' }))
    expect(await screen.findByText('Deleted "Red Couch".')).toBeInTheDocument()
    expect(mockedDelete).toHaveBeenCalledWith(1)
    expect(screen.queryByRole('button', { name: 'Red Couch' })).toBeNull()
  })

  it('can cancel a delete', async () => {
    mockedGetMine.mockResolvedValue([couch])
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Delete Red Couch' }))
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.getByRole('button', { name: 'Delete Red Couch' })).toBeInTheDocument()
    expect(mockedDelete).not.toHaveBeenCalled()
  })

  it('keeps the listing and explains when it cannot be deleted', async () => {
    mockedGetMine.mockResolvedValue([couch])
    mockedDelete.mockRejectedValue(new Error('Buyers have already asked about this listing'))
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Delete Red Couch' }))
    fireEvent.click(screen.getByRole('button', { name: 'Confirm deleting Red Couch' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Buyers have already asked')
    expect(screen.getByText('Red Couch')).toBeInTheDocument()
  })

  it('marks a listing as sold', async () => {
    mockedGetMine.mockResolvedValue([couch])
    mockedUpdate.mockResolvedValue({ ...couch, status: 'sold' })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Mark Red Couch as sold' }))
    await waitFor(() => expect(screen.getByRole('button', { name: 'Mark Red Couch as available' })).toBeInTheDocument())
    expect(mockedUpdate).toHaveBeenCalledWith(1, { status: 'sold' })
  })
})
