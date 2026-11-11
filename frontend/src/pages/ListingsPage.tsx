import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getListings } from "../api";
import type { Listing } from "../types";
import ListingCard from "../components/ListingCard";

export default function ListingsPage() {
  const [listings, setListings] = useState<Listing[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    getListings()
      .then(setListings)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <main className="container-fluid marketplace-content py-4">
      <h1 className="h4 mb-3">Browse listings</h1>
      {loading && <p role="status">Loading listings…</p>}
      {error && <p className="alert alert-danger" role="alert">Couldn't load listings: {error}</p>}
      {!loading && !error && listings.length === 0 && <p>No listings yet.</p>}
      {!loading && !error && listings.length > 0 && (
        <ul className="row row-cols-1 row-cols-sm-2 row-cols-md-3 row-cols-lg-4 row-cols-xl-5 g-3 list-unstyled">
          {listings.map((listing) => (
            <li key={listing.listing_id} className="col">
              <ListingCard
                listing={listing}
                onSelect={() => navigate(`/listings/${listing.listing_id}`)}
              />
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
