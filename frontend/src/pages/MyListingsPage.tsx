import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { getCurrentUser } from "../api";
import ListingCard from "../components/ListingCard";
import { deleteListing, getMyListings, updateListing } from "../sellerApi";
import type { Listing } from "../types";

interface Notice {
  text: string;
  kind: "success" | "danger";
}

export default function MyListingsPage() {
  const navigate = useNavigate();
  const [user] = useState(getCurrentUser);
  const [listings, setListings] = useState<Listing[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [notice, setNotice] = useState<Notice | null>(null);
  const [confirming, setConfirming] = useState<number | null>(null);
  const [busy, setBusy] = useState<number | null>(null);
  const userId = user?.user_id;

  useEffect(() => {
    if (userId === undefined) return;
    getMyListings()
      .then(setListings)
      .catch((cause: Error) => setLoadError(cause.message))
      .finally(() => setLoading(false));
  }, [userId]);

  async function remove(listing: Listing) {
    setBusy(listing.listing_id);
    setNotice(null);
    try {
      await deleteListing(listing.listing_id);
      setListings((current) => current.filter((item) => item.listing_id !== listing.listing_id));
      setNotice({ text: `Deleted "${listing.title}".`, kind: "success" });
    } catch (cause) {
      setNotice({ text: (cause as Error).message, kind: "danger" });
    } finally {
      setBusy(null);
      setConfirming(null);
    }
  }

  async function toggleSold(listing: Listing) {
    const status = listing.status === "sold" ? "available" : "sold";
    setBusy(listing.listing_id);
    setNotice(null);
    try {
      const updated = await updateListing(listing.listing_id, { status });
      setListings((current) => current.map((item) => (item.listing_id === updated.listing_id ? updated : item)));
    } catch (cause) {
      setNotice({ text: (cause as Error).message, kind: "danger" });
    } finally {
      setBusy(null);
    }
  }

  if (!user) {
    return (
      <main className="container py-4">
        <h1 className="h4 mb-3">My listings</h1>
        <p>You need to log in to see your listings.</p>
        <Link className="btn btn-primary" to="/login">Log in</Link>
      </main>
    );
  }

  return (
    <main className="container-fluid marketplace-content py-4">
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
        <h1 className="h4 mb-0">My listings</h1>
        <Link className="btn btn-primary" to="/sell">Sell an item</Link>
      </div>
      {notice && (
        <p className={`alert alert-${notice.kind}`} role={notice.kind === "danger" ? "alert" : "status"}>
          {notice.text}
        </p>
      )}
      {loading && <p role="status">Loading your listings…</p>}
      {loadError && <p className="alert alert-danger" role="alert">Couldn't load your listings: {loadError}</p>}
      {!loading && !loadError && listings.length === 0 && (
        <p>You haven't listed anything yet. <Link to="/sell">Sell your first item</Link>.</p>
      )}
      {!loading && !loadError && listings.length > 0 && (
        <ul className="row row-cols-1 row-cols-sm-2 row-cols-md-3 row-cols-lg-4 row-cols-xl-5 g-3 list-unstyled">
          {listings.map((listing) => {
            const { listing_id: id, title } = listing;
            const working = busy === id;
            return (
              <li key={id} className="col d-flex flex-column">
                <ListingCard listing={listing} onSelect={() => navigate(`/listings/${id}`)} />
                <p className="small text-muted mt-2 mb-1">Status: {listing.status}</p>
                {confirming === id ? (
                  <div className="d-flex flex-wrap gap-2">
                    <button type="button" className="btn btn-danger btn-sm" disabled={working}
                      aria-label={`Confirm deleting ${title}`} onClick={() => remove(listing)}>
                      {working ? "Deleting…" : "Confirm delete"}
                    </button>
                    <button type="button" className="btn btn-outline-secondary btn-sm" disabled={working}
                      onClick={() => setConfirming(null)}>
                      Cancel
                    </button>
                  </div>
                ) : (
                  <div className="d-flex flex-wrap gap-2">
                    <Link className="btn btn-outline-primary btn-sm" to={`/my-listings/${id}/edit`}
                      aria-label={`Edit ${title}`}>
                      Edit
                    </Link>
                    <button type="button" className="btn btn-outline-secondary btn-sm" disabled={working}
                      aria-label={`Mark ${title} as ${listing.status === "sold" ? "available" : "sold"}`}
                      onClick={() => toggleSold(listing)}>
                      {listing.status === "sold" ? "Mark available" : "Mark sold"}
                    </button>
                    <button type="button" className="btn btn-outline-danger btn-sm" disabled={working}
                      aria-label={`Delete ${title}`} onClick={() => setConfirming(id)}>
                      Delete
                    </button>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </main>
  );
}
