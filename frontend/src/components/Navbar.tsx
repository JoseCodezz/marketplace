import { Link, NavLink } from "react-router-dom";

export default function Navbar() {
  return (
    <nav className="navbar">
      <Link to="/listings" className="navbar__logo">Onward</Link>
      <input className="navbar__search" placeholder="Search" />
      <div className="navbar__links">
        <NavLink to="/messages">Messages</NavLink>
        <NavLink to="/orders">Orders</NavLink>
        <NavLink to="/profile">Profile</NavLink>
      </div>
    </nav>
  );
}