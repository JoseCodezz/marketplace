import { Navigate, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import ListingDetail from './pages/ListingDetail'
import LoginPage from './pages/LoginPage'
import ListingsPage from './pages/ListingsPage'
import NotFound from './pages/NotFound'
import PlaceholderPage from './pages/PlaceHolderPage'
import './App.css'
import RegisterPage from './pages/RegisterPage'
import { AuthProvider, ProtectedRoute } from './auth'

function App() {
  return (
    <AuthProvider>
      <Navbar />
      <Routes>
        <Route path="/" element={<Navigate to="/listings" replace />} />
        <Route path="/listings" element={<ListingsPage />} />
        <Route path="/listings/:id" element={<ListingDetail />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route element={<ProtectedRoute />}>
          <Route path="/messages" element={<PlaceholderPage title="Messages" />} />
          <Route path="/orders" element={<PlaceholderPage title="Orders" />} />
          <Route path="/profile" element={<PlaceholderPage title="Profile" />} />
        </Route>
        <Route path="*" element={<NotFound />} />
      </Routes>
    </AuthProvider>
  )
}

export default App
