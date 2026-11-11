export interface Listing {
    listing_id: number;
    seller_id: number;
    title: string;
    description: string;
    price: number;
    category: string;
    condition: string;
    tags: string[];
    status: "available" | "sold";
    images: string[];
}