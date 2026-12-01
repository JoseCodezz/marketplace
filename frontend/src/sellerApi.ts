import { API_URL, authFetch } from "./api";
import type { Listing } from "./types";

export const CATEGORIES = ["furniture", "home", "electronics", "clothing", "books", "other"];
export const CONDITIONS = ["new", "like new", "used", "refurbished"];

/** What the Sell form sends to the backend. The seller comes from the login token. */
export interface ListingInput {
  title: string;
  description: string;
  price: number;
  category: string;
  condition: string;
  tags: string[];
}

/** Raw text from the Sell form inputs. */
export interface ListingFormValues {
  title: string;
  description: string;
  price: string;
  category: string;
  condition: string;
  tags: string;
  imageUrl: string;
}

/** Check and clean up the form. Returns the listing to send, or an error message. */
export function readListingForm(values: ListingFormValues): { input: ListingInput | null; error: string } {
  const title = values.title.trim();
  const description = values.description.trim();
  const category = values.category.trim();
  if (!title || !description || !category) {
    return { input: null, error: "Title, description, and category are required." };
  }
  const priceText = values.price.trim();
  const price = Number(priceText);
  if (priceText === "" || !Number.isFinite(price) || price < 0) {
    return { input: null, error: "Price must be a number of 0 or more." };
  }
  const tags = [...new Set(values.tags.split(",").map((tag) => tag.trim().toLowerCase()).filter(Boolean))];
  return {
    input: {
      title,
      description,
      price: Math.round(price * 100) / 100,
      category,
      condition: values.condition.trim() || "used",
      tags,
    },
    error: "",
  };
}

async function failure(res: Response, action: string, conflict?: string): Promise<Error> {
  if (res.status === 401) return new Error(`Please log in again to ${action}.`);
  if (res.status === 403) return new Error("You can only change your own listings.");
  if (res.status === 409 && conflict) return new Error(conflict);
  try {
    const body = await res.json();
    if (body && typeof body.error === "string") return new Error(body.error);
  } catch {
    // no JSON body; fall through to the generic message
  }
  return new Error(`Could not ${action} (${res.status}).`);
}

function sendJson(method: string, body: unknown): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}

export async function getMyListings(): Promise<Listing[]> {
  const res = await authFetch(`${API_URL}/api/listings?seller=me`);
  if (!res.ok) throw await failure(res, "see your listings");
  return res.json();
}

export async function createListing(input: ListingInput): Promise<Listing> {
  const res = await authFetch(`${API_URL}/api/listings`, sendJson("POST", input));
  if (!res.ok) throw await failure(res, "post this listing");
  return res.json();
}

export async function updateListing(
  listingId: number,
  changes: Partial<ListingInput> & { status?: Listing["status"] },
): Promise<Listing> {
  const res = await authFetch(`${API_URL}/api/listings/${listingId}`, sendJson("PATCH", changes));
  if (!res.ok) {
    throw await failure(res, "update this listing", "This listing already has an order, so it can't be changed.");
  }
  return res.json();
}

export async function deleteListing(listingId: number): Promise<void> {
  const res = await authFetch(`${API_URL}/api/listings/${listingId}`, { method: "DELETE" });
  if (!res.ok) {
    throw await failure(res, "delete this listing",
      "Buyers have already asked about this listing, so it can't be deleted. Mark it as sold instead.");
  }
}

export async function addListingImage(listingId: number, imageUrl: string): Promise<void> {
  const res = await authFetch(`${API_URL}/api/listings/${listingId}/images`, sendJson("POST", { image_url: imageUrl }));
  if (!res.ok) throw await failure(res, "add this photo");
}
