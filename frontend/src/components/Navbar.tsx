import { Link, NavLink } from "react-router-dom";

export default function Navbar() {
  return (
    <nav className="navbar border-bottom" aria-label="Main navigation">
      <Link to="/listings" className="navbar__logo">Onward</Link>
      <input className="form-control navbar__search" aria-label="Search listings" placeholder="Search" />
      <div className="navbar__links">
        <NavLink to="/messages">Messages</NavLink>
        <NavLink to="/orders">Orders</NavLink>
        <NavLink to="/profile">Profile</NavLink>
        <NavLink to="/login">Login</NavLink>
      </div>
    </nav>
  );
}
