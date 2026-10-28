# Team 27 Marketplace - API Contract

Version 1.0.0

CSE 2102 - Marketplace for Secondhand Items - October 28, 2026

Base URL: http://127.0.0.1:5001. Requests and responses use application/json. All paths below are relative to this URL. Interactive documentation: /apidocs/. Machine-readable specification: /apispec_1.json.

Scope: 30 application operations using in-memory mock data. There is no database or persistent storage. Restarting the API resets records. Authentication and payment endpoints are demonstrations, without real sessions or provider calls. Use fictional test data only.

Conventions: IDs are positive integers. Money values are finite, nonnegative JSON numbers. Strings marked nonblank must contain non-whitespace text. All defined response fields are required. Arrays may be empty. Budget may be null. Timestamps are UTC ISO 8601 strings.

Every endpoint below lists its typed path/query/body inputs and response schema. Object response names refer to the complete typed data models in the next section; a suffix [] means an array of that model. A request body marked object contains JSON properties, with required/optional status shown per property.

Errors use the Error model: {"error": string}. Validation failures return 400. Unknown resources/routes return 404; unsupported methods return 405. Bodies above 1 MiB return 413. HEAD and OPTIONS are provided automatically by Flask and do not add business operations.

Query parameters not documented for a route are ignored. Unknown JSON properties are ignored by handlers; protected identifiers and listing status cannot be changed through PATCH. Profile/listing PATCH bodies must be nonempty. IDs supplied by the caller are not authenticated identities.

Design differences and remaining persistence, authorization, image-upload and payment work are recorded in docs/milestones/M5/README.md. The source specification is backend/openapi.json; this document is generated from it.

## Typed response models

### User

| Field | JSON type and constraints |
| --- | --- |
| user_id | integer (>= 1) |
| first_name | string (nonblank) |
| last_name | string (nonblank) |
| email | string (nonblank; email) |

### Listing

| Field | JSON type and constraints |
| --- | --- |
| listing_id | integer (>= 1) |
| seller_id | integer (>= 1) |
| title | string (nonblank) |
| description | string (nonblank) |
| price | number (>= 0) |
| category | string (nonblank) |
| condition | string (nonblank) |
| tags | string (nonblank)[] |
| status | string (one of: available, reserved, sold; nonblank) |
| images | string (nonblank; uri)[] |

### Inquiry

| Field | JSON type and constraints |
| --- | --- |
| inquiry_id | integer (>= 1) |
| listing_id | integer (>= 1) |
| buyer_id | integer (>= 1) |
| seller_id | integer (>= 1) |
| message | string (nonblank) |
| budget | number \| null (>= 0) |
| status | string (one of: pending, approved, rejected; nonblank) |

### Conversation

| Field | JSON type and constraints |
| --- | --- |
| conversation_id | integer (>= 1) |
| listing_id | integer (>= 1) |
| buyer_id | integer (>= 1) |
| seller_id | integer (>= 1) |

### Message

| Field | JSON type and constraints |
| --- | --- |
| message_id | integer (>= 1) |
| conversation_id | integer (>= 1) |
| sender_id | integer (>= 1) |
| text | string (nonblank) |
| sent_at | string (date-time) |
| read | boolean |

### Order

| Field | JSON type and constraints |
| --- | --- |
| order_id | integer (>= 1) |
| inquiry_id | integer (>= 1) |
| listing_id | integer (>= 1) |
| buyer_id | integer (>= 1) |
| seller_id | integer (>= 1) |
| title | string (nonblank) |
| total | number (>= 0) |
| status | string (one of: paid, refunded; nonblank) |
| paid_at | string (date-time) |

### Payment

| Field | JSON type and constraints |
| --- | --- |
| payment_id | integer (>= 1) |
| order_id | integer (>= 1) |
| buyer_id | integer (>= 1) |
| amount | number (>= 0) |
| method | string (one of: card; nonblank) |
| card_last_four | string (pattern: [0-9]{4}) |
| status | string (one of: succeeded, failed, refunded; nonblank) |

### Receipt

| Field | JSON type and constraints |
| --- | --- |
| receipt_number | string (nonblank) |
| order_id | integer (>= 1) |
| item | string (nonblank) |
| amount_paid | number (>= 0) |
| buyer_id | integer (>= 1) |
| seller_id | integer (>= 1) |
| paid_at | string (date-time) |

### ListingImages

| Field | JSON type and constraints |
| --- | --- |
| listing_id | integer (>= 1) |
| images | string (nonblank; uri)[] |

### ReadReceipt

| Field | JSON type and constraints |
| --- | --- |
| conversation_id | integer (>= 1) |
| marked_read | integer (>= 0) |

### Checkout

| Field | JSON type and constraints |
| --- | --- |
| order | Order |
| payment | Payment |

### Webhook

| Field | JSON type and constraints |
| --- | --- |
| received | boolean |
| payment | Payment |

### Error

| Field | JSON type and constraints |
| --- | --- |
| error | string (nonblank) |

### Notice

| Field | JSON type and constraints |
| --- | --- |
| message | string (nonblank) |

### Health

| Field | JSON type and constraints |
| --- | --- |
| status | string (one of: ok; nonblank) |

## Endpoint contract

### GET /health

Check API health

| Input | Type / required |
| --- | --- |
| None | No request input |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Health | Check API health |

### POST /api/auth/register

Register a mock account

| Input | Type / required |
| --- | --- |
| body (JSON) | object; required |
| body.first_name | string (nonblank); required |
| body.last_name | string (nonblank); required |
| body.email | string (nonblank; email); required |
| body.password | string (nonblank); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 201 / User | Register a mock account |
| 409 / Error | Email already registered. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

Credentials are in-memory test fixtures. No real password hashing or session is implemented.

### POST /api/auth/login

Verify mock credentials

| Input | Type / required |
| --- | --- |
| body (JSON) | object; required |
| body.email | string (nonblank; email); required |
| body.password | string (nonblank); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / User | Verify mock credentials |
| 401 / Error | Invalid email or password. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

Returns the public user; does not create a session or token. Seed login: jp@uconn.edu / hashed_pw_1.

### POST /api/auth/logout

Return a mock logout acknowledgement

| Input | Type / required |
| --- | --- |
| None | No request input |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Notice | Return a mock logout acknowledgement |

No input. No session is maintained in this milestone.

### GET /api/users/{user_id}

Get a public user

| Input | Type / required |
| --- | --- |
| path.user_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / User | Get a public user |
| 404 / Error | Resource not found. |

### PATCH /api/users/{user_id}

Update public user fields

| Input | Type / required |
| --- | --- |
| path.user_id | integer (>= 1); required |
| body (JSON) | object; required |
| body.first_name | string (nonblank); optional |
| body.last_name | string (nonblank); optional |
| body.email | string (nonblank; email); optional |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / User | Update public user fields |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |
| 404 / Error | Resource not found. |

Body must be nonempty. Only the three documented fields are editable; other fields are ignored. Email uniqueness on updates is deferred.

### GET /api/listings

Browse and filter listings

| Input | Type / required |
| --- | --- |
| query.seller_id | integer (>= 1); optional |
| query.category | string (nonblank); optional |
| query.tag | string (nonblank); optional |
| query.max_price | number (>= 0); optional |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Listing[] | Browse and filter listings |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

All filters are combined with AND. Returns all statuses, including reserved/sold. No pagination or recommendations in this stub.

### POST /api/listings

Create a listing

| Input | Type / required |
| --- | --- |
| body (JSON) | object; required |
| body.seller_id | integer (>= 1); required |
| body.title | string (nonblank); required |
| body.description | string (nonblank); required |
| body.price | number (>= 0); required |
| body.category | string (nonblank); required |
| body.condition | string (nonblank); optional |
| body.tags | string (nonblank)[]; optional |

| HTTP status / output type | Meaning |
| --- | --- |
| 201 / Listing | Create a listing |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

Default condition: used; tags: []; status: available; images: []. Add picture URLs with the images endpoint.

### GET /api/listings/{listing_id}

Get one listing

| Input | Type / required |
| --- | --- |
| path.listing_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Listing | Get one listing |
| 404 / Error | Resource not found. |

### PATCH /api/listings/{listing_id}

Edit an available listing

| Input | Type / required |
| --- | --- |
| path.listing_id | integer (>= 1); required |
| body (JSON) | object; required |
| body.title | string (nonblank); optional |
| body.description | string (nonblank); optional |
| body.price | number (>= 0); optional |
| body.category | string (nonblank); optional |
| body.condition | string (nonblank); optional |
| body.tags | string (nonblank)[]; optional |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Listing | Edit an available listing |
| 409 / Error | Reserved or sold listing cannot be edited. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |
| 404 / Error | Resource not found. |

Nonempty body. Undocumented fields (including status, seller_id and listing_id) are ignored. Status is managed by inquiry approval and checkout.

### DELETE /api/listings/{listing_id}

Delete an available listing

| Input | Type / required |
| --- | --- |
| path.listing_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Notice | Delete an available listing |
| 409 / Error | Reserved and sold listings are retained for transaction history. |
| 404 / Error | Resource not found. |

### GET /api/listings/{listing_id}/images

Get listing image URLs

| Input | Type / required |
| --- | --- |
| path.listing_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / ListingImages | Get listing image URLs |
| 404 / Error | Resource not found. |

### POST /api/listings/{listing_id}/images

Append a listing image URL

| Input | Type / required |
| --- | --- |
| path.listing_id | integer (>= 1); required |
| body (JSON) | object; required |
| body.image_url | string (nonblank; uri); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 201 / ListingImages | Append a listing image URL |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |
| 404 / Error | Resource not found. |

Accepts an HTTP(S) URL only; no binary upload, image download or file storage.

### POST /api/inquiries

Submit a purchase request

| Input | Type / required |
| --- | --- |
| body (JSON) | object; required |
| body.listing_id | integer (>= 1); required |
| body.buyer_id | integer (>= 1); required |
| body.message | string (nonblank); required |
| body.budget | number \| null (>= 0); optional |

| HTTP status / output type | Meaning |
| --- | --- |
| 201 / Inquiry | Submit a purchase request |
| 404 / Error | Listing not found. |
| 409 / Error | Listing unavailable or buyer is its seller. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

seller_id comes from the listing. Default budget: null; status: pending. Budget is informational; checkout uses listing price.

### GET /api/inquiries/{inquiry_id}

Get a purchase request

| Input | Type / required |
| --- | --- |
| path.inquiry_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Inquiry | Get a purchase request |
| 404 / Error | Resource not found. |

### GET /api/inquiries/mine

List a buyer's requests

| Input | Type / required |
| --- | --- |
| query.buyer_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Inquiry[] | List a buyer's requests |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

### GET /api/inquiries/seller

List requests on a seller's listings

| Input | Type / required |
| --- | --- |
| query.seller_id | integer (>= 1); required |
| query.listing_id | integer (>= 1); optional |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Inquiry[] | List requests on a seller's listings |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

### GET /api/inquiries/approved

List approved requests

| Input | Type / required |
| --- | --- |
| query.buyer_id | integer (>= 1); optional |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Inquiry[] | List approved requests |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

Without buyer_id, returns all approved mock requests.

### PATCH /api/inquiries/{inquiry_id}/status

Review a pending purchase request

| Input | Type / required |
| --- | --- |
| path.inquiry_id | integer (>= 1); required |
| body (JSON) | object; required |
| body.status | string (one of: approved, rejected; nonblank); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Inquiry | Review a pending purchase request |
| 409 / Error | Request already reviewed or listing unavailable. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |
| 404 / Error | Resource not found. |

Approval reserves the listing and rejects its other pending requests. Rejection leaves the listing available. Only pending requests can be reviewed.

### GET /api/conversations

List a user's conversations

| Input | Type / required |
| --- | --- |
| query.user_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Conversation[] | List a user's conversations |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

### POST /api/conversations

Start or reuse a conversation

| Input | Type / required |
| --- | --- |
| body (JSON) | object; required |
| body.listing_id | integer (>= 1); required |
| body.buyer_id | integer (>= 1); required |
| body.seller_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 201 / Conversation | Start or reuse a conversation |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |
| 200 / Conversation | Existing conversation reused. |

The same listing/buyer/seller tuple returns the existing conversation with 200. IDs are mock identifiers; relational integrity and ownership verification are deferred.

### GET /api/conversations/{conversation_id}/messages

Get messages oldest first

| Input | Type / required |
| --- | --- |
| path.conversation_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Message[] | Get messages oldest first |
| 404 / Error | Resource not found. |

### POST /api/conversations/{conversation_id}/messages

Send a message

| Input | Type / required |
| --- | --- |
| path.conversation_id | integer (>= 1); required |
| body (JSON) | object; required |
| body.sender_id | integer (>= 1); required |
| body.text | string (nonblank); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 201 / Message | Send a message |
| 403 / Error | Sender is not a participant. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |
| 404 / Error | Resource not found. |

sent_at is a UTC ISO 8601 timestamp; read defaults to false.

### PATCH /api/conversations/{conversation_id}/read

Mark incoming messages read

| Input | Type / required |
| --- | --- |
| path.conversation_id | integer (>= 1); required |
| body (JSON) | object; required |
| body.user_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / ReadReceipt | Mark incoming messages read |
| 403 / Error | Reader is not a participant. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |
| 404 / Error | Resource not found. |

Only unread messages from the other participant are marked. Repeating the call returns marked_read: 0.

### GET /api/orders

List orders for a buyer or seller

| Input | Type / required |
| --- | --- |
| query.buyer_id | integer (>= 1); optional |
| query.seller_id | integer (>= 1); optional |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Order[] | List orders for a buyer or seller |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

At least one query ID is required. If both are supplied, buyer_id takes precedence.

### GET /api/orders/{order_id}

Get an order

| Input | Type / required |
| --- | --- |
| path.order_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Order | Get an order |
| 404 / Error | Resource not found. |

### GET /api/orders/{order_id}/receipt

Get a JSON order receipt

| Input | Type / required |
| --- | --- |
| path.order_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Receipt | Get a JSON order receipt |
| 404 / Error | Resource not found. |

A historical receipt, including after a refund; amount_paid records the original payment amount. This endpoint does not generate a PDF.

### POST /api/payments/checkout

Simulate checkout for an approved request

| Input | Type / required |
| --- | --- |
| body (JSON) | object; required |
| body.inquiry_id | integer (>= 1); required |
| body.card_number | string (pattern: [0-9]{16}); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 201 / Checkout | Simulate checkout for an approved request |
| 404 / Error | Inquiry or listing not found. |
| 409 / Error | Inquiry not approved, already paid, or listing not reserved. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

Mock only: use fictional test digits. No provider call or real charge. Creates a paid order and succeeded payment at listing price; listing becomes sold. Stores only the last four digits.

### GET /api/payments/{payment_id}

Get a mock payment

| Input | Type / required |
| --- | --- |
| path.payment_id | integer (>= 1); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Payment | Get a mock payment |
| 404 / Error | Resource not found. |

### POST /api/payments/webhook

Simulate a provider status callback

| Input | Type / required |
| --- | --- |
| body (JSON) | object; required |
| body.payment_id | integer (>= 1); required |
| body.status | string (one of: succeeded, failed, refunded; nonblank); required |

| HTTP status / output type | Meaning |
| --- | --- |
| 200 / Webhook | Simulate a provider status callback |
| 404 / Error | Payment not found. |
| 400 / Error | Missing required input, invalid JSON, or invalid input type/format. |

Unsigned local stub. Updates payment status. Refunded also marks its order refunded; succeeded/failed do not change order status. Do not expose as a real provider webhook.
