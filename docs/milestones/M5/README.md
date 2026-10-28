# Milestone 5 - API stubs and CI/CD

The API Contract is delivered as `API-Contract.pdf`, with a searchable Markdown
copy. Both are generated from `backend/openapi.json`, which also supplies Swagger
and request validation. All 30 application operations are documented with method,
route, typed path/query/body inputs, typed response schemas, and status codes.

## Mapping to the prior design

The API implements registration/login, public user reads/edits, listing browsing
and filtering, listing creation/edit/deletion, image URLs, purchase inquiries and
seller review, conversations/messages/read receipts, mock checkout, orders and
receipts. These map to M2 requirements and the nine M4 sequence flows. The HLD's
existing `/api` prefixes are preserved.

This milestone deliberately replaces M4 database/provider lifelines with
module-level mock lists. Records reset on restart, IDs are process-local, and the
single-process development server is not a production deployment.

Implementation differences from M4:

- Login returns a public mock user; no cookie, token, password hashing, session or
  account ownership enforcement is implemented. Participant IDs are supplied by
  the caller. These are integration fixtures, not authorization controls.
- Pictures are HTTP(S) URL strings appended separately, rather than binary
  uploads or persisted image files.
- Approving an inquiry reserves its listing and rejects other pending inquiries.
  Reviewed inquiries cannot be approved again. Reserved/sold listings cannot be
  edited or deleted, preserving transaction history. New requests require an
  available listing, and sellers cannot request their own items.
- Mock checkout succeeds synchronously with fictional 16-digit test strings.
  It charges no money and calls no provider. An approved inquiry can be paid once,
  using the listing price; its optional budget is informational. Only the last
  four digits are retained. There is no asynchronous checkout session.
- The unsigned webhook is a local test endpoint. It changes payment status;
  refunds also mark the order refunded. Other payment statuses do not change
  order status. A receipt retains the original payment amount after a refund.
- Notifications are represented by refreshed inquiry/message status. There is no
  email, push delivery, recommendation engine or administrator role yet.
- Request types and numeric filters are validated before handlers execute.
  Foreign-key checks beyond the existing lookup paths, email uniqueness on
  profile edits, and authenticated ownership remain future backend work.

The M4 sequence diagrams remain design artifacts for later persistence and
authentication work; this file records the differences for the current stubs.

## Verification and delivery

Run the root README's build, pylint and pytest commands. The HTTP suite covers all
30 operations, expected errors, JSON validation and a complete inquiry-to-receipt
flow. The CI workflow retains the team's working self-hosted Linux runner and
checks both PRs and pushes to `develop` and `main`.

The feature PR needs a teammate review before merging into `develop`. Then use a
reviewed PR from `develop` to `main` and confirm a successful Actions run there
before the deadline. Human teammate review and the TA's live lab/project-board
review cannot be replaced by automated checks.

## Regenerate the contract documents

The PDF generator is a documentation tool, outside the Flask runtime. It requires
ReportLab (`python -m pip install reportlab==4.4.9`). From the repository root:

```sh
python docs/milestones/M5/build_contract.py
```

This regenerates the Markdown and PDF from the authoritative JSON specification.
Review both outputs whenever route schemas or behavior change.
