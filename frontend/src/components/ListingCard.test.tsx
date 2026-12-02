import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import ListingCard from './ListingCard.tsx'
import type { Listing } from '../types.ts'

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
  images: ['https://example.com/red-couch.jpg'],
}

describe('ListingCard', () => {
  it('shows the title, price, and tags', () => {
    render(<ListingCard listing={listing} />)
    expect(screen.getByText('Red Couch')).toBeInTheDocument()
    expect(screen.getByText('$89')).toBeInTheDocument()
    expect(screen.getByText('red')).toBeInTheDocument()
    expect(screen.getByText('furniture')).toBeInTheDocument()
  })

  it('shows the first image using the title as alt text', () => {
    render(<ListingCard listing={listing} />)
    expect(screen.getByAltText('Red Couch')).toHaveAttribute(
      'src',
      'https://example.com/red-couch.jpg',
    )
  })

  it('falls back to the placeholder when the image fails to load', () => {
    render(<ListingCard listing={listing} />)
    fireEvent.error(screen.getByAltText('Red Couch'))
    expect(screen.queryByRole('img')).toBeNull()
  })

  it('shows a placeholder instead of an image when there are no images', () => {
    render(<ListingCard listing={{ ...listing, images: [] }} />)
    expect(screen.queryByRole('img')).toBeNull()
  })

  it('calls onSelect with the listing when the card is clicked', () => {
    const onSelect = vi.fn()
    render(<ListingCard listing={listing} onSelect={onSelect} />)
    fireEvent.click(screen.getByText('Red Couch'))
    expect(onSelect).toHaveBeenCalledTimes(1)
    expect(onSelect).toHaveBeenCalledWith(listing)
  })

  it('does not fail when clicked without an onSelect handler', () => {
    render(<ListingCard listing={listing} />)
    expect(() => fireEvent.click(screen.getByText('Red Couch'))).not.toThrow()
  })
})
