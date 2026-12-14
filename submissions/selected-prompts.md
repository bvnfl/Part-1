# Selected development prompts

The following prompts document the main requests used to build, verify, and prepare RoamReady for submission.

## Application implementation

> Do this assignment for me.

This request was accompanied by the Assignment 1 overview PDF. The resulting work created the separate Vue frontend and FastAPI backend, CSV search, SQLite persistence, booking CRUD, tests, setup documentation, and handoff notes.

## Submission reports

> Have a report.md file for me to send to Part 1 submission and Part 2 submission as well.

This produced separate `report.md` files using the required Part 1 and Part 2 heading structures.

## Repository checkpoint

> Commit the reviewed work, push it to GitHub and identify exact Part 1 commit.

This created the Git repository, published it to GitHub, and recorded the exact checkpoint links in the reports.

## Official course data

The official `hotels.csv`, `trips.csv`, `users.csv`, and `bookings.csv` files were supplied with their data guide and relationship diagram. The application was updated to preserve the text IDs, seed all four SQLite tables once, search by city or hotel, calculate stay prices, and manage booking dates and statuses.

## Verification evidence

> Add these into report md for Part 1.

> These are the needed files, put them into report md and push to GitHub.

These requests added the Boston and Miami search screenshots plus the initial, created, edited, and deleted booking-history screenshots to the repository and reports.

## Assignment 2 Part 1 extension

> do all of assignment 2 part 1 for me to submit

This request led to an audit of the attached assignment brief and the existing project, followed by implementation of exact U.S. ZIP verification, Geoapify Places search within 5 km, a typed discovery API, a synchronized Leaflet list/map interface, distinct loading/error/empty states, backend tests, research notes, an early mockup, and the revised Part 1 submission report.

The first production build exposed a missing Leaflet dependency because the initial restricted installation had not completed. After the exact dependency installation was approved and completed, the Vite server was restarted and the backend test suite, frontend build, linters, live provider request, and rendered map were checked again.

## Assignment 3.1 research and design

> do assignment 3.1 first and we can continue after

This request was accompanied by the Assignment 3 overview PDF. The work was deliberately limited to the Research and Design milestone: a 70-second paced-breathing proposal, experience flow, research-to-design traceability, model boundary, proposed SQLite records and API contracts, personalization/control tradeoffs, failure behavior, open questions, submission report, and AI-use disclosure. No working mental-health application or clinical effectiveness is claimed.

The first PDF extraction attempt used a system `pdftotext` command that was not available. The approach was revised to the bundled Python `pdfplumber` runtime, followed by Poppler rendering and visual review of the pages containing the milestone and submission requirements. This failed/revised approach is retained because it changed the evidence-gathering method without changing the assignment interpretation.
