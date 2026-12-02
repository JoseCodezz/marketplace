import type { FormEvent } from "react";
import { Link, NavLink, useNavigate, useSearchParams } from "react-router-dom";

export default function Navbar() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const currentSearch = searchParams.get("q") ?? "";

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const search = String(new FormData(event.currentTarget).get("q") ?? "").trim();
    navigate(search ? `/listings?q=${encodeURIComponent(search)}` : "/listings");
  }

  return (
    <nav className="navbar border-bottom" aria-label="Main navigation">
      <Link to="/listings" className="navbar__logo">Onward</Link>
      <form role="search" onSubmit={handleSearch} style={{ display: "contents" }}>
        <input
          key={currentSearch}
          name="q"
          type="search"
          defaultValue={currentSearch}
          className="form-control navbar__search"
          aria-label="Search listings"
          placeholder="Search"
        />
      </form>
      <div className="navbar__links">
        <NavLink to="/sell">Sell</NavLink>
        <NavLink to="/my-listings">My Listings</NavLink>
        <NavLink to="/messages">Messages</NavLink>
        <NavLink to="/orders">Orders</NavLink>
        <NavLink to="/profile">Profile</NavLink>
        <NavLink to="/login">Login</NavLink>
      </div>
    </nav>
  );
}
