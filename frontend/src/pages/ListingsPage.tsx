import { useEffect, useState } from "react";
import { getListings } from "../api";
import type { Listing } from "../types";
import ListingCard from "../components/ListingCard";

export default function ListingsPage() {
  const [listings, setListings] = useState<Listing[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getListings()
      .then(setListings)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Loading listings…</p>;
  if (error) return <p role="alert">Couldn't load listings: {error}</p>;
  if (listings.length === 0) return <p>No listings yet.</p>;

  return (
    <ul>
      <div className="listing-grid">
        {listings.map((l) => (
          <ListingCard key={l.listing_id} listing={l} />
        ))}
      </div>
    </ul>
  );
}