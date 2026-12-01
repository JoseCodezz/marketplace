import { useState } from "react";
import type { Listing } from "../types";

interface ListingCardProps {
  listing: Listing;
  onSelect?: (listing: Listing) => void;
}

export default function ListingCard({ listing, onSelect }: ListingCardProps) {
  const [imageFailed, setImageFailed] = useState(false);
  // A broken image link falls back to the gray placeholder.
  const image = imageFailed ? undefined : listing.images[0];

  return (
    <article className="card h-100 listing-card">
      {image ? (
        <img src={image} alt={listing.title} onError={() => setImageFailed(true)} />
      ) : (
        <div className="listing-card__placeholder" />
      )}
      <div className="card-body listing-card__body">
        <h2 className="h6 card-title">
          {onSelect ? (
            <button type="button" className="btn btn-link stretched-link p-0 text-start text-reset" onClick={() => onSelect(listing)}>
              {listing.title}
            </button>
          ) : listing.title}
        </h2>
        <p>${listing.price}</p>
        <div className="listing-card__tags">
          Tags:
          {listing.tags.map((tag) => (
            <span key={tag} className="badge text-bg-light border ms-1">{tag}</span>
          ))}
        </div>
      </div>
    </article>
  );
}
