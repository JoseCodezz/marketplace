import { useEffect, useState } from 'react'
import { Link, useParams, useNavigate} from 'react-router-dom'
import { fetchListing, formatPrice, type Listing } from './listingApi'
import { getCurrentUser, startConversation } from '../api'

type Status = 'loading' | 'found' | 'not-found' | 'error'

function ListingDetail() {
  const { id } = useParams()
  const [listing, setListing] = useState<Listing | null>(null)
  const [status, setStatus] = useState<Status>('loading')
  const navigate = useNavigate()
  const user = getCurrentUser()
  const [failedImages, setFailedImages] = useState<string[]>([])

  useEffect(() => {
    if (!id) return
    fetchListing(id)
      .then((data) => {
        setListing(data)
        setStatus(data ? 'found' : 'not-found')
      })
      .catch(() => setStatus('error'))
  }, [id])
  async function handleMessage() {
    if(!user) {
      navigate("/login") 
      return
    }
    const convo = await startConversation(
      listing!.listing_id, user.user_id, listing!.seller_id
    )
    navigate(`/messages/${convo.conversation_id}`)
  }

  if (status === 'loading') {
    return <p className="container py-4">Loading...</p>
  }
  if (status === 'not-found') {
    return (
      <main className="container py-4">
        <p>Listing not found.</p>
        <Link to="/listings">Back to listings</Link>
      </main>
    )
  }
  if (status === 'error' || !listing) {
    return <p className="container py-4">Could not load this listing. Is the backend running?</p>
  }

  // Broken image links are hidden; if none load, the "No photos" box shows instead.
  const images = listing.images.filter((url) => !failedImages.includes(url))

  return (
    <main className="container py-4">
      <Link to="/listings" className="btn btn-outline-secondary mb-3">
        Back to listings
      </Link>
      <div className="row g-4">
        <div className="col-md-6">
          {images.length > 0 ? (
            images.map((url) => (
              <img
                key={url}
                src={url}
                alt={listing.title}
                className="img-fluid rounded mb-2"
                onError={() => setFailedImages((failed) => [...failed, url])}
              />
            ))
          ) : (
            <div className="ratio ratio-4x3 rounded bg-body-secondary text-secondary"><div className="d-grid align-items-center text-center">No photos</div></div>
          )}
        </div>
        <div className="col-md-6">
          <h1>{listing.title}</h1>
          <p className="h4">{formatPrice(listing.price)}</p>
          <p>
            <span className="badge bg-secondary me-2">{listing.condition}</span>
            <span className="badge bg-success">{listing.status}</span>
          </p>
          <p>{listing.description}</p>
            {user?.user_id !== listing.seller_id && <button className='btn btn-primary mb-3' onClick={handleMessage}>Message seller</button>}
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
    </main>
  )
}

export default ListingDetail
