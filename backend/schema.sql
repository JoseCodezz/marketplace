CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE listings (
    listing_id INTEGER PRIMARY KEY,
    seller_id INTEGER NOT NULL REFERENCES users(user_id),
    title VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    category VARCHAR(50) NOT NULL,
    condition VARCHAR(50) NOT NULL DEFAULT 'used',
    status VARCHAR(20) NOT NULL DEFAULT 'available'
        CHECK (status IN ('available', 'sold'))
);

CREATE TABLE listing_images (
    image_id INTEGER PRIMARY KEY,
    listing_id INTEGER NOT NULL REFERENCES listings(listing_id) ON DELETE CASCADE,
    image_url VARCHAR(250) NOT NULL
);

CREATE TABLE tags (
    tag_id INTEGER PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE listing_tags (
    listing_id INTEGER NOT NULL REFERENCES listings(listing_id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(tag_id),
    PRIMARY KEY (listing_id, tag_id)
);

CREATE TABLE inquiries (
    inquiry_id INTEGER PRIMARY KEY,
    listing_id INTEGER NOT NULL REFERENCES listings(listing_id),
    buyer_id INTEGER NOT NULL REFERENCES users(user_id),
    seller_id INTEGER NOT NULL REFERENCES users(user_id),
    message TEXT NOT NULL,
    budget DECIMAL(10, 2) CHECK (budget >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX one_approved_buyer ON inquiries(listing_id) WHERE status = 'approved';

CREATE TABLE conversations (
    conversation_id INTEGER PRIMARY KEY,
    listing_id INTEGER NOT NULL REFERENCES listings(listing_id),
    buyer_id INTEGER NOT NULL REFERENCES users(user_id),
    seller_id INTEGER NOT NULL REFERENCES users(user_id),
    UNIQUE (listing_id, buyer_id, seller_id)
);

CREATE TABLE messages (
    message_id INTEGER PRIMARY KEY,
    conversation_id INTEGER NOT NULL REFERENCES conversations(conversation_id),
    sender_id INTEGER NOT NULL REFERENCES users(user_id),
    text TEXT NOT NULL,
    sent_at TIMESTAMP NOT NULL,
    read INTEGER NOT NULL DEFAULT 0 CHECK (read IN (0, 1))
);

CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY,
    inquiry_id INTEGER NOT NULL UNIQUE REFERENCES inquiries(inquiry_id),
    listing_id INTEGER NOT NULL UNIQUE REFERENCES listings(listing_id),
    buyer_id INTEGER NOT NULL REFERENCES users(user_id),
    seller_id INTEGER NOT NULL REFERENCES users(user_id),
    title VARCHAR(100) NOT NULL,
    total DECIMAL(10, 2) NOT NULL CHECK (total >= 0),
    status VARCHAR(20) NOT NULL CHECK (status IN ('paid', 'refunded')),
    paid_at TIMESTAMP NOT NULL
);

CREATE TABLE payments (
    payment_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL UNIQUE REFERENCES orders(order_id),
    buyer_id INTEGER NOT NULL REFERENCES users(user_id),
    amount DECIMAL(10, 2) NOT NULL CHECK (amount >= 0),
    method VARCHAR(30) NOT NULL,
    card_last_four VARCHAR(4) NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('succeeded', 'failed', 'refunded'))
);

CREATE TABLE receipts (
    receipt_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL UNIQUE REFERENCES orders(order_id),
    receipt_number VARCHAR(30) NOT NULL UNIQUE,
    issued_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token VARCHAR(64) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT (datetime('now')),
    expires_at TIMESTAMP NOT NULL
);
