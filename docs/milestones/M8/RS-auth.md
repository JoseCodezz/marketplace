# RS frontend authentication (Milestone 8)

Branch: `feature/rohan-m8`, based on `origin/develop` at `ebb080e`.

## Board tasks

- T27-286: AuthProvider, session restoration, shared authenticated API helper.
- T27-287: registration, confirmation validation, duplicate-account errors, login handoff.
- T27-288: login, destination restoration, welcome/logout navbar, logout failure feedback.
- T27-289: protect Messages, Orders, and Profile; public listings remain accessible.

## Integration contract and remaining dependency

These frontend tasks require GS's session issuance and `/api/auth/me` tasks
(T27-283 and T27-284 on the supplied board). They are not implemented in
`develop` at the base commit. This is a proposed integration contract to review
with the backend owner, not a claim that a team agreement already exists.

- `POST /api/auth/register`: `{first_name,last_name,email,password}`; 201 public
  user, 400 invalid fields, 409 duplicate email. Registration then opens Login.
- `POST /api/auth/login`: `{email,password}`; 200 `{token: string}` for bearer
  sessions, or 200 public user plus an HttpOnly session cookie. 401 bad credentials.
- `GET /api/auth/me`: 200 public user `{user_id,first_name,last_name,email}`;
  401 absent/invalid/expired session. The frontend calls it on startup and after
  login, and never grants access solely from a cached user or login response.
- `POST /api/auth/logout`: revoke the server session; return 200 or 204.
- Authenticated requests include `Authorization: Bearer <token>` when supplied
  and `credentials: include`. Bearer tokens live in tab-scoped sessionStorage,
  survive refresh, and clear on logout/401. Passwords and public user records are
  never persisted by the frontend. Cookie sessions can work with storage disabled.
- For separate frontend/backend origins, backend CORS must allow the exact
  frontend origin, credentials, Content-Type, and Authorization. Cookie sessions
  also require appropriate SameSite/Secure settings and CSRF protection on writes.
- The shared helper handles 401 by clearing authentication. New private API
  consumers should use `apiRequest`; the backend must enforce authorization too.

The current backend supports actual registration but still returns only a public
user from login, has no `/me`, and does not revoke sessions on logout. Consequently
end-to-end authenticated login remains blocked until those backend tasks merge.
Messages, Orders, and Profile retain their existing placeholder content, behind
route protection. No seller-edit UI was assigned to RS in the supplied board.

## Validation

From `frontend`: `npm ci`, `npm test`, `npm run build`, `npm run lint`.
Tests cover registration, login errors and redirects, verified session restoration,
protected access, token propagation, expiration, and logout success/failure.

After the backend session tasks merge, run Flask on port 5001 and Vite on 5173:
register a new account, log in, visit `/orders`, refresh, log out, and revisit
`/orders`. Confirm expired/revoked sessions redirect to Login and duplicate email
registration displays a useful error. Complete this real integration check before
marking the entire authentication feature done on the board.
