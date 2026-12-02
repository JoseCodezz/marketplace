import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import SellPage from './SellPage.tsx'
import { getCurrentUser, type SessionUser } from '../api.ts'
import { addListingImage, createListing, updateListing } from '../sellerApi.ts'
import { fetchListing } from './listingApi.ts'
import type { Listing } from '../types.ts'

vi.mock('../api.ts', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../api.ts')>()),
  getCurrentUser: vi.fn(),
}))
vi.mock('../sellerApi.ts', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../sellerApi.ts')>()),
  createListing: vi.fn(),
  updateListing: vi.fn(),
  addListingImage: vi.fn(),
}))
vi.mock('./listingApi.ts', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./listingApi.ts')>()),
  fetchListing: vi.fn(),
}))

const mockedUser = vi.mocked(getCurrentUser)
const mockedCreate = vi.mocked(createListing)
const mockedUpdate = vi.mocked(updateListing)
const mockedAddImage = vi.mocked(addListingImage)
const mockedFetch = vi.mocked(fetchListing)

const seller: SessionUser = { user_id: 3, first_name: 'amareen', last_name: 'singh', email: 'as@uconn.edu' }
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

function renderAt(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/sell" element={<SellPage />} />
        <Route path="/my-listings/:id/edit" element={<SellPage />} />
        <Route path="/listings/:id" element={<p>Listing page</p>} />
      </Routes>
    </MemoryRouter>,
  )
}

function fillForm() {
  fireEvent.change(screen.getByLabelText('Title'), { target: { value: 'Desk chair' } })
  fireEvent.change(screen.getByLabelText('Description'), { target: { value: 'Comfy chair' } })
  fireEvent.change(screen.getByLabelText('Price ($)'), { target: { value: '25' } })
  fireEvent.change(screen.getByLabelText('Tags (comma separated)'), { target: { value: 'wood' } })
}

beforeEach(() => {
  vi.resetAllMocks()
  mockedUser.mockReturnValue(seller)
})

describe('SellPage', () => {
  it('asks you to log in first', () => {
    mockedUser.mockReturnValue(null)
    renderAt('/sell')
    expect(screen.getByText(/need to log in before you can sell/i)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Log in' })).toHaveAttribute('href', '/login')
  })

  it('posts the listing and opens its page', async () => {
    mockedCreate.mockResolvedValue({ ...couch, listing_id: 9 })
    renderAt('/sell')
    fillForm()
    fireEvent.click(screen.getByRole('button', { name: 'Post listing' }))
    expect(await screen.findByText('Listing page')).toBeInTheDocument()
    expect(mockedCreate).toHaveBeenCalledWith({
      title: 'Desk chair',
      description: 'Comfy chair',
      price: 25,
      category: 'furniture',
      condition: 'used',
      tags: ['wood'],
    })
    expect(mockedAddImage).not.toHaveBeenCalled()
  })

  it('adds the photo link after creating the listing', async () => {
    mockedCreate.mockResolvedValue({ ...couch, listing_id: 9 })
    renderAt('/sell')
    fillForm()
    fireEvent.change(screen.getByLabelText('Photo link (optional)'), { target: { value: '/images/chair.jpg' } })
    fireEvent.click(screen.getByRole('button', { name: 'Post listing' }))
    await screen.findByText('Listing page')
    expect(mockedAddImage).toHaveBeenCalledWith(9, '/images/chair.jpg')
  })

  it('shows form problems without calling the backend', () => {
    renderAt('/sell')
    fillForm()
    fireEvent.change(screen.getByLabelText('Price ($)'), { target: { value: '-5' } })
    fireEvent.click(screen.getByRole('button', { name: 'Post listing' }))
    expect(screen.getByRole('alert')).toHaveTextContent(/price/i)
    expect(mockedCreate).not.toHaveBeenCalled()
  })

  it('shows backend errors', async () => {
    mockedCreate.mockRejectedValue(new Error('Please log in again to post this listing.'))
    renderAt('/sell')
    fillForm()
    fireEvent.click(screen.getByRole('button', { name: 'Post listing' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Please log in again')
  })

  it('fills in your listing and saves the edit', async () => {
    mockedFetch.mockResolvedValue(couch)
    mockedUpdate.mockResolvedValue({ ...couch, price: 80 })
    renderAt('/my-listings/1/edit')
    expect(await screen.findByDisplayValue('Red Couch')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Price ($)'), { target: { value: '80' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByText('Listing page')).toBeInTheDocument()
    expect(mockedUpdate).toHaveBeenCalledWith(1, expect.objectContaining({ title: 'Red Couch', price: 80 }))
  })

  it("won't edit someone else's listing", async () => {
    mockedFetch.mockResolvedValue({ ...couch, seller_id: 2 })
    renderAt('/my-listings/1/edit')
    expect(await screen.findByRole('alert')).toHaveTextContent(/only edit your own/i)
  })

  it('says when the listing does not exist', async () => {
    mockedFetch.mockResolvedValue(null)
    renderAt('/my-listings/99/edit')
    expect(await screen.findByRole('alert')).toHaveTextContent(/not found/i)
  })
})
