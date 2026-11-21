# CSE 2102 Team 27 Development Branch
Jose Pomavilla - jep23020

Giancarlo Stabler - gis22008

Amareen Singh - ams23015

Rohan Sinha - ros21012

## Jira Board
https://uconn-team-k1ef2gis.atlassian.net/jira/software/projects/T27/boards/5/backlog

## Figma Prototype
https://www.figma.com/design/hwIRixznQo7lT6uXMw2vxW/Untitled?node-id=0-1&t=oYw6YJs4bUPv1S2e-1 

## Run the backend directly

Use Python 3.12. From the repository root:

```sh
python -m venv venv
```

Activate it with `venv\Scripts\activate` on Windows or `source venv/bin/activate`
on macOS/Linux, then run:

```sh
python -m pip install -r backend/requirements.txt
python backend/db.py
python backend/main.py
```

The initialization command creates `backend/marketplace.db` from
`backend/schema.sql` and `backend/seed.sql`. Running it again preserves existing
records. Server startup also initializes a new database automatically. Set
`DATABASE_PATH` before starting to use a different file. Database files are not
committed to Git.

The API runs at http://localhost:5001. Open http://localhost:5001/apidocs to view
the generated Swagger documentation and try the endpoints. The seeded login is
`jp@uconn.edu` with password `hashed_pw_1`.

Passwords are stored as salted PBKDF2 hashes (see `backend/passwords.py`). Databases
created before hashing are upgraded automatically the next time the server starts.

Login checks the stored credentials and returns a session token (valid for 7 days).
Send it as `Authorization: Bearer <token>`; `GET /api/auth/me` returns the logged-in user
and `POST /api/auth/logout` ends the session. Checkout
records a payment in SQLite without charging a payment provider.

## Run with Docker

Start Docker Desktop with Linux containers, then run these commands from the
repository root:

```sh
docker build -t team27-marketplace:Team27 .
docker run --rm --name team27-api -p 127.0.0.1:5001:5001 -v team27-data:/data team27-marketplace:Team27
```

The image name and tag include Team27 to identify our team. On first startup the container creates
and seeds `/data/marketplace.db`. The `team27-data` volume keeps that database
when the container is stopped or replaced. Subsequent starts preserve its data.
The API and Swagger URLs are the same as above. Stop the foreground server with
Ctrl+C before running another server on port 5001.

## Checks

With the virtual environment active:

```sh
python -m pylint --recursive=y ./backend
python -m pytest ./backend
```

Tests send HTTP requests to a local server and use a separate temporary SQLite
database per test. They do not change the development database. GitHub Actions
runs these checks on pushes and pull requests to `develop` and `main`.

## Run the frontend with the backend

1. In the first terminal, follow [Run the backend directly](#run-the-backend-directly)
   or [Run with Docker](#run-with-docker). Leave the server running on port 5001.
2. In a second terminal, use Node.js 22.13 or later and run from the repository root:

   ```sh
   cd frontend
   npm ci
   npm run dev -- --port 5173 --strictPort
   ```

3. Open http://localhost:5173. The home route opens Browse Listings. Click a
   listing to see its details from the seeded SQLite database.
4. Open **Register** to create an account, or **Login** with the seeded credentials
   above. Login saves a bearer session token in this tab and verifies it through
   `/api/auth/me`. Visit **Orders**, refresh to confirm session restoration, then
   **Log out** and revisit Orders to confirm that Login is required.

Vite uses `http://localhost:5001` by default. For a different backend, copy
`frontend/.env.example` to `frontend/.env.local`, change `VITE_API_URL`, and
restart Vite.

From `frontend/`, run `npm test`, `npm run coverage`, `npm run lint`, or
`npm run build`. Messages, Orders, and Profile are placeholder routes.

## Milestone 8 authentication frontend

RS's registration, auth context, navbar, and protected routes are documented in
[the M8 authentication integration notes](docs/milestones/M8/RS-auth.md).
Registration, login, session restoration, logout, and protected routes use the live
backend. The notes record the implemented bearer-token contract and validation.
