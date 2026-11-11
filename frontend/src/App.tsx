import { Navigate, Route, Routes } from 'react-router-dom'
import ListingDetail from './pages/ListingDetail'
import ListingsPage from './pages/ListingsPage'
import NotFound from './pages/NotFound'
import './App.css'

function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/listings" replace />} />
      <Route path="/listings" element={<ListingsPage />} />
      <Route path="/listings/:id" element={<ListingDetail />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}

export default App