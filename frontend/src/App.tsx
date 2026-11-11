import { Navigate, Route, Routes } from 'react-router-dom'
import ListingDetail from './pages/ListingDetail'
import NotFound from './pages/NotFound'

function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/listings" replace />} />
      <Route path="/listings" element={<p className="container py-4">Listings page goes here</p>} />
      <Route path="/listings/:id" element={<ListingDetail />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}

export default App