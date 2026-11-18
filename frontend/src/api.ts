import type {Listing} from "./types";

export const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:5001").replace(/\/+$/, "");

export async function getListings(search = ""): Promise<Listing[]> {
    const query = search.trim();
    const url = query
        ? `${API_URL}/api/listings?q=${encodeURIComponent(query)}`
        : `${API_URL}/api/listings`;
    const res = await fetch(url);
    if(!res.ok) throw new Error(`Failed to load listings (${res.status})`);
    return res.json();
}

export async function login(email: string, password: string): Promise<{ first_name: string }> {
    const response = await fetch(`${API_URL}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
    });

    if (response.status === 401) throw new Error("Invalid email or password.");
    if (response.status === 400) throw new Error("Enter a valid email and password.");
    if (!response.ok) throw new Error("Login is unavailable. Try again.");
    return response.json();
}
