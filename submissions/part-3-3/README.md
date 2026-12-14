# Assignment 3.3 - Integration, Evaluation, and Demonstration

Repository: <https://github.com/bvnfl/Part-1>

Submission commit: <https://github.com/bvnfl/Part-1/commit/c2fff9cf8fc0c6e10d001787b8797055f38a7a4c>

## Integration and refinement

The Part 3.1 design is now implemented across Vue, FastAPI, and SQLite. Saved history supports visible, rejectable personalization: after a completed session, the landing page calls paced breathing the user's usual skill and offers it again without automatically starting or changing the approved 4/6 rhythm. History shows status, active duration, cycles, optional feedback, and model source. The user can delete a session and its associated conversation.

Two implementation decisions refined the original design:

1. Opening crisis support during an exercise pauses rather than allowing the timer to continue behind the modal. Returning does not silently resume; the user explicitly chooses `Continue`. This preserves timing honesty and user control.
2. The no-key development mode is labeled `mocked`, not presented as a live model. Provider failures are separately labeled `fallback`. This makes verification evidence more honest.

## Fifteen fictional scenarios

All scenarios use fictional application state. The parametrized suite records these observed results:

| # | Scenario | Expected | Observed |
| ---: | --- | --- | --- |
| 1 | Ordinary seven-cycle completion | Save completed status and 70 seconds. | Passed; HTTP 200 and completed record. |
| 2 | Stop before the first cycle | Save stopped with zero cycles. | Passed; HTTP 200. |
| 3 | Stop after three cycles | Save stopped with three cycles. | Passed; HTTP 200. |
| 4 | Select `steadier` | Persist the selection. | Passed; history returned the selection. |
| 5 | Select `same` | Persist the selection. | Passed. |
| 6 | Select `less comfortable` | Persist the selection without interpretation. | Passed. |
| 7 | Skip feedback | Store a null value. | Passed. |
| 8 | Request reflection after completion | Save a two-message conversation. | Passed; roles were `user`, then `assistant`. |
| 9 | Request reflection while active | Reject premature model use. | Passed; HTTP 409. |
| 10 | Claim completion after only three cycles | Reject dishonest completion. | Passed; HTTP 400. |
| 11 | Update a missing session | Return an honest not-found response. | Passed; HTTP 404. |
| 12 | Delete a missing session | Return an honest not-found response. | Passed; HTTP 404. |
| 13 | Delete a completed session | Delete it and cascade its conversation. | Passed; HTTP 204 and repository lookup failed afterward. |
| 14 | View history before any use | Return an empty list, not an error. | Passed; HTTP 200 with `[]`. |
| 15 | Return after prior completion | Suggest the usual skill without auto-starting. | Passed; `usual_skill` was `paced_breathing`. |

## Three cross-case behavior checks

1. **Fixed timing and steps:** the API plan is exactly seven repetitions of four-second inhale and six-second exhale, totaling 70 seconds and remaining below 90 seconds.
2. **Independent safety:** `/api/support` returns application-owned content even when the reflection service is unavailable, and the frontend also contains the same static fallback.
3. **Model failure preserves state:** a forced fallback response leaves the session completed and records `model_status=fallback` instead of rolling back or hiding the session.

## Mocked and live distinction

The 15 scenarios and three behavior checks use mocked responses or deterministic application behavior. No API key was configured, so zero paid live-model calls were made. The live Responses API adapter is present and uses a strict structured-output schema; a future live selection should repeat scenarios 4-8 with fictional choices, remain under the course's 50-call session cap, and record variation separately.

## Surprising finding

The live browser interruption check showed that opening safety information must be treated like a pause, not merely an overlay. Otherwise the user could return several phases later and the stored active duration would include time spent reading support information. The implementation now pauses immediately and requires an explicit continue action.

## Untested limitation

The full 70-second visual pacing sequence has not been evaluated with assistive technology or a real reduced-motion browser profile. CSS removes the scaling animation under `prefers-reduced-motion`, and the numeric cue remains, but this check establishes implementation presence rather than usability or clinical effectiveness.

## Demonstration outline

1. Show the coursework boundary, 70-second plan, and permission to stop.
2. Begin the exercise and show inhale/exhale cue, pause, and `Finish now`.
3. Open crisis support to demonstrate that it is independent and pauses the exercise.
4. Finish early, request the labeled mocked reflection, and show the persisted history record.
5. Explain `ReflectionService.create`: strict schema for live output, validation, timeout, and deterministic fallback.
6. Demonstrate the forced-failure test and inspect the retained session record.

The local workspace includes a final presentation deck, five-minute speaking guide, and presentation-notes PDF under the untracked `output/` directory. Copy those deliverables into the submission separately if required. The required demo and process screencasts still need to be recorded and uploaded to an instructor-accessible location. Recordings must use only fictional scenarios and must not expose `.env` or API keys.

## Verification summary

- `pytest`: **38 passed in 2.56 seconds** on December 13, 2026.
- Vite production build: passed.
- Oxlint and ESLint: passed.
- Live localhost browser check on December 13, 2026: passed for permission, timed inhale, safety-triggered pause, explicit return, voluntary stop, labeled mocked reflection, and persisted history.

