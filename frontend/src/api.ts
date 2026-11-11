import type {Listing} from "./types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:5001";

export async function getListings(): Promise<Listing[]> {
    const res = await fetch(`${API_URL}/api/listings`);
    if(!res.ok) throw new Error('Failed to load listings (${res.status})');
    return res.json();
    
}