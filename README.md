# CSE 2102 Team 27 Development Branch
Jose Pomavilla - jep23020

Giancarlo Stabler - gis22008

Amareen Singh - ams23015

Rohan Sinha - ros21012

## Jira Board
https://uconn-team-k1ef2gis.atlassian.net/jira/software/projects/T27/boards/5/backlog

## Figma Prototype
https://www.figma.com/design/hwIRixznQo7lT6uXMw2vxW/Untitled?node-id=0-1&t=oYw6YJs4bUPv1S2e-1 

## Milestone 5: Flask API stubs

`backend/` contains the in-memory marketplace API. `frontend/` is reserved for the
future UI milestone. There is no database connection; restarting the server resets
all mock records. Authentication and payment operations are demonstrations only.
Use fictional credentials and payment digits.

From the repository root, using Python 3.12:

```sh
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements-dev.txt
python backend/main.py
```

The server listens at `http://127.0.0.1:5001`. Open `/health` for a health check,
`/apidocs/` for interactive Swagger documentation, or `/apispec_1.json` for the
machine-readable contract. A mock login is `jp@uconn.edu` / `hashed_pw_1`.

```sh
python -m compileall -q ./backend
python -m pylint --recursive=y ./backend
python -m pytest ./backend -q
```

Tests start a real local HTTP server on a free port and send HTTP requests with
Python's standard library. Every business endpoint and health route is covered;
mock data is restored between tests. The API directly uses only Flask, Flask-Cors
and Flasgger, plus Python's standard library. Pylint and pytest are development tools.

The CI workflow runs on every push and pull request to `main` or `develop` using
the team's existing self-hosted Linux runner. It installs dependencies, checks the
installation, compiles `./backend`, lints `./backend` without suppressions, and runs
HTTP tests under `./backend`.

- [API Contract PDF](docs/milestones/M5/API-Contract.pdf)
- [Readable API Contract](docs/milestones/M5/API-Contract.md)
- [Design changes and milestone handoff](docs/milestones/M5/README.md)
- Authoritative schemas and operation definitions: `backend/openapi.json`.

Work is pushed to a feature branch and reviewed through a PR into `develop`.
After teammate review and passing CI, promote `develop` to `main` through another
reviewed PR. The graded submission must be on `main` with a successful Actions run.
