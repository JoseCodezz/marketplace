# RS frontend authentication (Milestone 8)

Branch: `feature/rohan-m8`. Updated from `origin/develop` at `3f4b90b`
(PR #53, sessions authentication) on November 20, 2026.

## Completed RS tasks

- T27-286: AuthProvider, verified session restoration, shared authenticated API helper.
- T27-287: registration, confirmation validation, duplicate-account errors, login handoff.
- T27-288: login, destination restoration, welcome/logout navbar, logout failure feedback.
- T27-289: protect Messages, Orders, and Profile; public listings remain accessible.

GS's T27-283/T27-284 session work is now merged into the local branch. The earlier
backend dependency is resolved. Messages, Orders, and Profile still contain their
existing placeholders; the RS task adds authentication protection to those routes,
not their underlying messaging/order/profile functionality.

## Implemented API contract

- `POST /api/auth/register`: `{first_name,last_name,email,password}`; 201 public
  user, 400 invalid fields, 409 duplicate email. Registration then opens Login.
- `POST /api/auth/login`: `{email,password}`; 200 public user fields plus `token`.
  The token expires after seven days. 401 indicates bad credentials.
- `GET /api/auth/me`: 200 public user `{user_id,first_name,last_name,email}`;
  401 absent/invalid/expired session. The frontend verifies it on startup and after
  login, never granting access solely from a cached user or login response.
- `POST /api/auth/logout`: revoke the supplied bearer token; 200 acknowledgment.
- Private requests use `Authorization: Bearer <token>`. Tokens live in tab-scoped
  sessionStorage, survive refresh, and clear on logout/401. Passwords and public
  user records are never persisted by the frontend. Blocked storage is reported
  as a login error. New private API consumers should use `apiRequest`.
- Requests explicitly omit cookie credentials. This matches the backend's bearer
  authentication and Flask-CORS configuration. `credentials: include` would make
  the browser reject cross-origin responses without Access-Control-Allow-Credentials.
- Backend authorization remains essential; frontend route protection only controls
  which screens render. Other team-owned API authorization and seller editing work
  are outside these four RS tasks.

## Validation

From `frontend`: `npm run coverage`, `npm run build`, `npm run lint`.
From the repository root: `python -m pytest ./backend`,
`python -m pylint --recursive=y ./backend`.

On November 20, local backend checks passed: 190 tests, pylint 10.00/10. Frontend
checks passed: 57 tests, production build, ESLint, and the coverage run.

A real Chrome browser was tested against Vite on `http://127.0.0.1:5174` and Flask
on port 5001 using an isolated `.local-checks/auth-smoke.db`, not the development
database. The browser used the actual cross-origin API, without mocked responses:

1. Direct access to `/orders` while logged out redirected to Login.
2. Registration created a synthetic account and opened Login.
3. Wrong credentials displayed an error and allowed retry.
4. Correct credentials restored the original `/orders` destination and welcome/logout navbar.
5. Refresh restored the session and retained protected access.
6. Logout removed access; revisiting `/orders` redirected to Login.
7. Duplicate email registration displayed the account-conflict error.
8. Expiring the synthetic account's session in the isolated database, then refreshing,
   redirected to Login and removed authenticated navbar state.

Checks are local, not a claim about hosted CI results. The branch still needs to
be pushed and reviewed through the team's PR workflow before merging. Full-app
Docker delivery and the milestone video are team deliverables, not verified here;
the existing Dockerfile currently packages the backend only.
