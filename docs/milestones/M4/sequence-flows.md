# Milestone 4 - Rohan Sinha sequence diagrams

Owner: Rohan Sinha (RS). Jira scope: T27-77 through T27-83, T27-88, and T27-89.

## Flow identification

Each numbered `.drawio` file is an editable diagrams.net source, with user, React, Flask API and SQLite lifelines. Solid arrows are calls; dashed arrows are responses. Yellow boxes show server processing. Alternatives and failure rules are stated below each sequence. Happy paths are read top to bottom.

| File | Distinct flow |
| --- | --- |
| sequence-01-register.drawio | Register account |
| sequence-02-login.drawio | Log in |
| sequence-03-browse-listings.drawio | Browse, filter and view listing |
| sequence-04-post-item.drawio | Post an item with pictures |
| sequence-05-submit-request.drawio | Submit a purchase request |
| sequence-06-review-requests.drawio | Review requests and select a buyer |
| sequence-07-messaging.drawio | Start conversation and exchange messages |
| sequence-08-checkout-receipt.drawio | Pay for an approved item and retrieve receipt |
| sequence-09-manage-listing.drawio | Edit or remove a seller listing |

## Basis and boundaries

Flows follow `docs/milestones/M2/M2.pdf`, the existing M4 use case diagram, and endpoint names in `hld-marketplace.drawio` on develop at e93bcbe. The M3 PDF contains only a Figma link; prototype screens have not been independently verified. This is a proposed design, not a claim that APIs are implemented.

Register and login are distinct because account creation hashes and writes credentials while login verifies credentials and establishes a session. Browse/filter/detail share a read flow; edit/delete share an ownership-checked management flow. Accept/reject share a review flow, with conditional state changes explicitly labeled. Messaging includes conversation creation, history and sending. Checkout includes a separate asynchronous provider callback and receipt retrieval. Account-specific request/order views reuse authenticated reads rather than introducing a new transaction flow.

Design assumptions to confirm with the team: session-cookie authentication; an accepted inquiry closes a listing to further selection; payment provider vendor remains undecided; buyer status and message updates use refresh rather than an unplanned push service. Notifications in M2 are represented by persisted statuses visible on refresh; proactive delivery needs a separate agreed transport. Digital payment is included because it appears in both M2 and the HLD. Request approval is not payment completion. Transaction history is preserved when deletion is unsafe.

## Jira handoff

T27-77: major flows identified above. T27-78 through T27-81: sequence 01-04. T27-82: sequence 05-09. T27-83: all files use sequence-NN-description naming. T27-88: sources stored in docs/milestones/M4 as required by the grading section. T27-89: feature branch and pull requests. Jira cards require manual status updates unless a connected Jira session becomes available.
