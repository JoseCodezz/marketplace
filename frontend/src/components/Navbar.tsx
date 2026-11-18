import { useState } from 'react';
import { useAuth } from '../auth-context';
import type { FormEvent } from "react";
import { Link, NavLink, useNavigate, useSearchParams } from "react-router-dom";

export default function Navbar() {
  const navigate = useNavigate();
  const { user, loading, error, signOut } = useAuth();
  const [pending, setPending] = useState(false);
  async function handleLogout() {
    setPending(true);
    await signOut();
    setPending(false);
    navigate('/login');
  }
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
        <NavLink to="/messages">Messages</NavLink>
        <NavLink to="/orders">Orders</NavLink>
        <NavLink to="/profile">Profile</NavLink>
        <span role="status">{loading ? "Checking session…" : user ? `Welcome, ${user.first_name}` : ""}</span>
        {!loading && (user ? <button className="btn btn-outline-secondary btn-sm" disabled={pending} onClick={handleLogout}>{pending ? "Logging out…" : "Log out"}</button> : <><NavLink to="/login">Login</NavLink><NavLink to="/register">Register</NavLink></>)}
        {error && <span role="alert">{error}</span>}
      </div>
    </nav>
  );
}
