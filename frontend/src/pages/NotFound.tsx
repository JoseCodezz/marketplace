import { Link } from 'react-router-dom'

function NotFound() {
  return (
    <div className="container py-4">
      <h1>Page not found</h1>
      <Link to="/listings">Go to listings</Link>
    </div>
  )
}

export default NotFound