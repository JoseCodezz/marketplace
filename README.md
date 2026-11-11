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

Login checks the stored credentials but does not create a session. Checkout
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

## Run with frontend

## Running the App (Backend + Frontend)

Run the backend and frontend in **two separate terminals**, both starting from the repo root.

### 1. Backend (Flask, port 5001)

```bash
python3 -m venv venv            # first time only
source venv/bin/activate
pip install -r backend/requirements.txt   # first time only
cd backend
python main.py
```

The API runs at http://localhost:5001. Swagger docs are at http://localhost:5001/apidocs.

### 2. Frontend (React + Vite, port 5173)

```bash
cd frontend
npm install        # first time only
npm run dev
```

Open http://localhost:5173. The frontend calls the backend at `http://localhost:5001` by default.
To use a different backend URL, create `frontend/.env` with:

```
VITE_API_URL=http://localhost:5001
```

### Frontend Tests

```bash
cd frontend
npm test              # run unit tests
npm run coverage      # run tests with a coverage report
```

### Screens

- `/listings`: browse all listings (fetched from the backend)
- `/listings/:id`: listing detail page (click any card)
- `/messages`, `/orders`, `/profile`: placeholder pages, reachable from the navbar