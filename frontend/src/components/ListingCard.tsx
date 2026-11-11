import type { Listing } from "../types";

interface ListingCardProps {
  listing: Listing;
  onSelect?: (listing: Listing) => void;
}

export default function ListingCard({ listing, onSelect }: ListingCardProps) {
  const image = listing.images[0];

  return (
    <div className="listing-card" onClick={() => onSelect?.(listing)}>
      {image ? (
        <img src={image} alt={listing.title} />
      ) : (
        <div className="listing-card__placeholder" />
      )}
      <div className="listing-card__body">
        <h3>{listing.title}</h3>
        <p>${listing.price}</p>
        <div className="listing-card__tags">
          Tags:
          {listing.tags.map((tag) => (
            <span key={tag} className="tag">{tag}</span>
          ))}
        </div>
      </div>
    </div>
  );
}