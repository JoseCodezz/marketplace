import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { getCurrentUser } from "../api";
import { fetchListing } from "./listingApi";
import {
  CATEGORIES,
  CONDITIONS,
  addListingImage,
  createListing,
  readListingForm,
  updateListing,
  type ListingFormValues,
} from "../sellerApi";

const EMPTY_FORM: ListingFormValues = {
  title: "",
  description: "",
  price: "",
  category: "furniture",
  condition: "used",
  tags: "",
  imageUrl: "",
};

type LoadState = "loading" | "ready" | "missing" | "not-yours" | "error";

/** /sell creates a listing; /my-listings/:id/edit edits one. */
export default function SellPage() {
  const { id } = useParams();
  // The key gives each listing (and "new") a fresh form.
  return <ListingForm key={id ?? "new"} listingId={id} />;
}

function ListingForm({ listingId }: { listingId?: string }) {
  const editing = listingId !== undefined;
  const navigate = useNavigate();
  const [user] = useState(getCurrentUser);
  const [values, setValues] = useState<ListingFormValues>(EMPTY_FORM);
  const [loadState, setLoadState] = useState<LoadState>(editing ? "loading" : "ready");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const userId = user?.user_id;

  useEffect(() => {
    if (!listingId || userId === undefined) return undefined;
    let ignore = false;
    fetchListing(listingId)
      .then((listing) => {
        if (ignore) return;
        if (!listing) {
          setLoadState("missing");
        } else if (listing.seller_id !== userId) {
          setLoadState("not-yours");
        } else {
          setValues({
            title: listing.title,
            description: listing.description,
            price: String(listing.price),
            category: listing.category,
            condition: listing.condition,
            tags: listing.tags.join(", "),
            imageUrl: "",
          });
          setLoadState("ready");
        }
      })
      .catch(() => {
        if (!ignore) setLoadState("error");
      });
    return () => {
      ignore = true;
    };
  }, [listingId, userId]);

  function update(field: keyof ListingFormValues) {
    return (event: ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
      const { value } = event.target;
      setValues((current) => ({ ...current, [field]: value }));
    };
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    const { input, error: formError } = readListingForm(values);
    if (!input) {
      setError(formError);
      return;
    }
    setError("");
    setSaving(true);
    try {
      const saved = listingId ? await updateListing(Number(listingId), input) : await createListing(input);
      const imageUrl = values.imageUrl.trim();
      if (imageUrl) await addListingImage(saved.listing_id, imageUrl);
      navigate(`/listings/${saved.listing_id}`);
    } catch (cause) {
      setError(cause instanceof TypeError ? "Could not reach the backend. Try again." : (cause as Error).message);
      setSaving(false);
    }
  }

  const heading = editing ? "Edit listing" : "Sell an item";

  if (!user) {
    return (
      <main className="container py-4">
        <h1 className="h4 mb-3">{heading}</h1>
        <p>You need to log in before you can {editing ? "edit" : "sell"} items.</p>
        <Link className="btn btn-primary" to="/login">Log in</Link>
      </main>
    );
  }
  if (loadState !== "ready") {
    const messages: Record<Exclude<LoadState, "ready">, string> = {
      loading: "Loading listing…",
      missing: "Listing not found.",
      "not-yours": "You can only edit your own listings.",
      error: "Could not load this listing. Is the backend running?",
    };
    return (
      <main className="container py-4">
        <h1 className="h4 mb-3">{heading}</h1>
        <p role={loadState === "loading" ? "status" : "alert"}>{messages[loadState]}</p>
        {loadState !== "loading" && <Link to="/my-listings">Back to my listings</Link>}
      </main>
    );
  }

  const categories = CATEGORIES.includes(values.category) ? CATEGORIES : [...CATEGORIES, values.category];
  const conditions = CONDITIONS.includes(values.condition) ? CONDITIONS : [...CONDITIONS, values.condition];

  return (
    <main className="container py-4">
      <section className="card mx-auto" style={{ maxWidth: "40rem" }}>
        <div className="card-body p-4">
          <h1 className="h4 mb-3">{heading}</h1>
          <form onSubmit={submit} noValidate>
            <label className="form-label" htmlFor="listing-title">Title</label>
            <input className="form-control mb-3" id="listing-title" value={values.title}
              onChange={update("title")} maxLength={100} required />

            <label className="form-label" htmlFor="listing-description">Description</label>
            <textarea className="form-control mb-3" id="listing-description" rows={4}
              value={values.description} onChange={update("description")} required />

            <div className="row g-3 mb-3">
              <div className="col-sm-4">
                <label className="form-label" htmlFor="listing-price">Price ($)</label>
                <input className="form-control" id="listing-price" type="number" min="0" step="0.01"
                  inputMode="decimal" value={values.price} onChange={update("price")} required />
              </div>
              <div className="col-sm-4">
                <label className="form-label" htmlFor="listing-category">Category</label>
                <select className="form-select" id="listing-category" value={values.category}
                  onChange={update("category")}>
                  {categories.map((category) => <option key={category} value={category}>{category}</option>)}
                </select>
              </div>
              <div className="col-sm-4">
                <label className="form-label" htmlFor="listing-condition">Condition</label>
                <select className="form-select" id="listing-condition" value={values.condition}
                  onChange={update("condition")}>
                  {conditions.map((condition) => <option key={condition} value={condition}>{condition}</option>)}
                </select>
              </div>
            </div>

            <label className="form-label" htmlFor="listing-tags">Tags (comma separated)</label>
            <input className="form-control mb-3" id="listing-tags" value={values.tags}
              onChange={update("tags")} placeholder="wood, desk" />

            <label className="form-label" htmlFor="listing-image">Photo link (optional)</label>
            <input className="form-control mb-1" id="listing-image" value={values.imageUrl}
              onChange={update("imageUrl")} placeholder="https://… or /images/red_couch.jpg" />
            <p className="form-text mb-3">
              {editing ? "Adds another photo to this listing." : "You can add more photos later by editing the listing."}
            </p>

            {error && <p className="alert alert-danger" role="alert">{error}</p>}
            <div className="d-flex gap-2">
              <button className="btn btn-primary" type="submit" disabled={saving}>
                {saving ? "Saving…" : editing ? "Save changes" : "Post listing"}
              </button>
              <Link className="btn btn-outline-secondary" to={editing ? "/my-listings" : "/listings"}>Cancel</Link>
            </div>
          </form>
        </div>
      </section>
    </main>
  );
}
