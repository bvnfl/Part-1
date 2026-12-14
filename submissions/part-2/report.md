# RoamReady - Assignment 2.2 Part 2

Repository: <https://github.com/bvnfl/Part-1>

Submission branch: `codex/assignment4-complete`

Verified implementation commit: <https://github.com/bvnfl/Part-1/commit/5b955c9f50917bae17776810363579389e3692b5>

Demo video: **Add an instructor-accessible recorded demonstration URL before Canvas submission.**

## Implemented sub-problem

Part 1 hotel discovery remains available through the existing typed FastAPI endpoints and SQLite-backed repository. Part 2 adds local hotel storage with clearly labeled simulated nightly rates and room availability, plus the revised October 1 business-intelligence endpoint and interface.

The Hotels screen implements the complete required flow:

1. The user asks a question about saved hotels.
2. The configured OpenAI model receives the restricted hotel schema and proposes one SQLite `SELECT` query.
3. The backend normalizes the proposal, rejects non-`SELECT`, multi-statement, comment-bearing, mutating, PRAGMA, attachment, and out-of-schema SQL, then applies a 25-row limit.
4. SQLite executes the checked read-only query over `saved_hotels` and `demo_hotel_nights`.
5. The original question and retrieved records are sent to the model for a grounded answer.
6. The Vue interface displays the answer and the complete trace: question, proposed SQL, executed SQL, and retrieved records.

Credentials and model requests remain on the backend. The interface labels nightly rates and availability as simulated classroom data. When `OPENAI_API_KEY` is absent or the provider fails, the application preserves the database retrieval workflow using labeled deterministic mock/fallback output rather than presenting it as a live model result.

## API contract

`POST /api/hotels/ask`

Request:

```json
{"question":"What is the cheapest available saved hotel night?"}
```

Response fields are `question`, `proposed_sql`, `executed_sql`, `records`, `answer`, and `source`. The `source` value is `live`, `mocked`, or `fallback` so the demonstration cannot confuse simulated and live model behavior.

## Expected versus observed verification

| Check | Expected | Observed |
| --- | --- | --- |
| Local saved-hotel retrieval | Saved hotels and five fictional demo nights persist in SQLite. | Automated repository and endpoint tests passed; manually edited demo values remain intact across repeat saves. |
| Grounded question | A question produces proposed SQL, checked SQL, retrieved records, and an answer based only on those records. | The known-data test retrieved `Classroom Hotel` and the answer cited its date, rate, and availability. |
| SQL safety | Mutating or unrelated SQL cannot execute. | `DELETE FROM saved_hotels` was rejected by the validator; only the two documented hotel tables are allowed. |
| Missing model key | The UI must not imply a live model call. | The response and interface displayed `mocked answer`; retrieval still used SQLite and disclosed simulated data. |
| Frontend production check | Vue compiles and lint passes. | Vite production build, Oxlint, and ESLint passed. |
| Regression check | Existing travel, mental-health prototype, and simulated-market behavior remain tested. | All 48 backend tests passed in GitHub Actions, followed by the frontend production build and both linters. |

## AI disclosure

AI-assisted development was used to interpret the revised prompt, implement the bounded RAG workflow, create tests, and revise this report. The submitted application itself uses OpenAI only when the user supplies `OPENAI_API_KEY`; no credential is committed. The final verification in this environment used the explicitly labeled mocked path because no API key was configured.

## Remaining submission limitation

The implementation, report, tests, and repository are complete. Canvas still requires an instructor-accessible recorded demonstration showing the question, proposed SQL, retrieved records, displayed answer, and expected-versus-observed verification. A genuinely live LLM demonstration additionally requires the student's own configured provider credential.
