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
export interface SessionUser {
    user_id: number;
    first_name: string;
    last_name: string;
    email: string;
}
export async function login(email: string, password: string): Promise<SessionUser> {
    const response = await fetch(`${API_URL}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
    });
    if (response.status === 401) throw new Error("Invalid email or password.");
    if (response.status === 400) throw new Error("Enter a valid email and password.");
    if (!response.ok) throw new Error("Login is unavailable. Try again.");
    const data = await response.json();
    const { token, ...user } = data;
    localStorage.setItem("onward_session", JSON.stringify({ user, token }));
    return user;
}
 export function getCurrentUser(): SessionUser | null {
    const saved = localStorage.getItem("onward_session");
    if(saved === null) return null;
    const session = JSON.parse(saved);
    return session.user;
}
export function getToken( ): string | null {
    const saved = localStorage.getItem("onward_session");
    if(saved === null) return null;
    const session = JSON.parse(saved);
    return session.token;
}
export function authFetch(url: string, options: RequestInit ={}) : Promise<Response> {
    const headers = new Headers(options.headers);
    const token = getToken();
    if(token !== null) headers.set("Authorization", `Bearer ${token}`);
    return fetch(url, { ...options, headers});
}
export async function logout(): Promise<void> {
    try {
        await authFetch(`${API_URL}/api/auth/logout`, {method:"POST"}); 
    } catch {// still log out locally if the backend is down
    }
    localStorage.removeItem("onward_session");
}
export interface Conversation {
    conversation_id: number;
    listing_id : number;
    buyer_id: number;
    seller_id: number;
    listing_title: string;
    buyer_name: string;
    seller_name: string;
}
export interface Message {
    message_id: number;
    conversation_id: number;
    sender_id: number;
    text: string; 
    sent_at: string;
    read: boolean;
}
export async function getConversations(userId: number): Promise<Conversation[]>{
    const res = await authFetch(`${API_URL}/api/conversations?user_id=${userId}`)
    if(!res.ok) throw new Error(`Failed to load Conversations (${res.status})`);
    return res.json();
}
export async function getMessages(conversationId: number): Promise<Message[]>{
    const res = await authFetch(`${API_URL}/api/conversations/${conversationId}/messages`)
    if(!res.ok) throw new Error(`Failed to load Messages (${res.status})`);
    return res.json();
}
export async function sendMessage(conversationId: number, senderId: number, text: string): Promise<Message> {
    const res = await authFetch(`${API_URL}/api/conversations/${conversationId}/messages`, {
        method: "POST",
        headers: {"Content-Type": "application/json" },
        body: JSON.stringify({ sender_id: senderId, text })
    });
    if(!res.ok) throw new Error(`Failed to send Message (${res.status})`);
    return res.json();
}
export async function startConversation(listingId: number, buyerId: number, sellerId: number): Promise<Conversation> {
    const res = await authFetch(`${API_URL}/api/conversations`, {
        method: "POST",
        headers: {"Content-Type": "application/json" },
        body: JSON.stringify({listing_id:listingId, buyer_id:buyerId, seller_id:sellerId})
    });
    if(!res.ok) throw new Error(`Failed to start conversation (${res.status})`);
    return res.json();
}
export async function markRead(conversationId: number, userId: number): Promise<void> {
    const res = await authFetch(`${API_URL}/api/conversations/${conversationId}/read`, {
        method: "PATCH",
        headers: {"Content-Type": "application/json" },
        body: JSON.stringify({user_id: userId})
    });
    if(!res.ok) throw new Error(`Failed to mark read (${res.status})`);
}