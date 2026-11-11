import { describe, expect, it } from 'vitest'
import { formatPrice } from './listingApi'

describe('formatPrice', () => {
  it.each([[0, '$0.00'], [89, '$89.00'], [19.5, '$19.50']])(
    'formats %s as %s',
    (price, formatted) => {
      expect(formatPrice(price)).toBe(formatted)
    },
  )
})
