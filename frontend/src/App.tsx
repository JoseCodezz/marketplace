import { Navigate, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import ListingDetail from './pages/ListingDetail'
import LoginPage from './pages/LoginPage'
import MessagesPage from './pages/MessagesPage'
import ListingsPage from './pages/ListingsPage'
import MyListingsPage from './pages/MyListingsPage'
import NotFound from './pages/NotFound'
import PlaceholderPage from './pages/PlaceHolderPage'
import SellPage from './pages/SellPage'
import './App.css'

function App() {
  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/" element={<Navigate to="/listings" replace />} />
        <Route path="/listings" element={<ListingsPage />} />
        <Route path="/listings/:id" element={<ListingDetail />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/messages" element={<MessagesPage/>} />
        <Route path="/messages/:id" element={<MessagesPage/>} />
        <Route path="/sell" element={<SellPage />} />
        <Route path="/my-listings" element={<MyListingsPage />} />
        <Route path="/my-listings/:id/edit" element={<SellPage />} />
        <Route path="/orders" element={<PlaceholderPage title="Orders" />} />
        <Route path="/profile" element={<PlaceholderPage title="Profile" />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </>
  )
}

export default App
