import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { fetchListing, formatPrice, type Listing } from './listingApi'

type Status = 'loading' | 'found' | 'not-found' | 'error'

function ListingDetail() {
  const { id } = useParams()
  const [listing, setListing] = useState<Listing | null>(null)
  const [status, setStatus] = useState<Status>('loading')

  useEffect(() => {
    if (!id) return
    fetchListing(id)
      .then((data) => {
        setListing(data)
        setStatus(data ? 'found' : 'not-found')
      })
      .catch(() => setStatus('error'))
  }, [id])

  if (status === 'loading') {
    return <p className="container py-4">Loading...</p>
  }
  if (status === 'not-found') {
    return (
      <div className="container py-4">
        <p>Listing not found.</p>
        <Link to="/listings">Back to listings</Link>
      </div>
    )
  }
  if (status === 'error' || !listing) {
    return <p className="container py-4">Could not load this listing. Is the backend running?</p>
  }

  return (
    <div className="container py-4">
      <Link to="/listings" className="btn btn-outline-secondary mb-3">
        Back to listings
      </Link>
      <div className="row">
        <div className="col-md-6">
          {listing.images.length > 0 ? (
            listing.images.map((url) => (
              <img key={url} src={url} alt={listing.title} className="img-fluid rounded mb-2" />
            ))
          ) : (
            <div className="border rounded p-5 text-center text-muted">No photos</div>
          )}
        </div>
        <div className="col-md-6">
          <h1>{listing.title}</h1>
          <h3>{formatPrice(listing.price)}</h3>
          <p>
            <span className="badge bg-secondary me-2">{listing.condition}</span>
            <span className="badge bg-success">{listing.status}</span>
          </p>
          <p>{listing.description}</p>
          <p className="text-muted">Category: {listing.category}</p>
          <div>
            {listing.tags.map((tag) => (
              <span key={tag} className="badge bg-light text-dark me-1">
                #{tag}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export default ListingDetail