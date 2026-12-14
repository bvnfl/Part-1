# Assignment 3.2 - Working Application and Safety

Repository: <https://github.com/bvnfl/Part-1>

Submission commit: <https://github.com/bvnfl/Part-1/commit/c2fff9cf8fc0c6e10d001787b8797055f38a7a4c>

## What is complete

Steady is a working Vue, FastAPI, and SQLite coursework prototype for paced breathing. A user can review the 4-second inhale/6-second exhale pattern, begin seven cycles, pause, resume, finish early without penalty, complete the planned 70-second exercise, optionally select lightweight feedback, request a brief reflection, review saved history, and delete a saved session.

The persistent `Crisis support` action is present on landing, permission, exercise, completion, and history screens. Its application-owned modal states that the prototype is not monitored, directs immediate danger to local emergency services, and provides U.S. 988 call/text and official chat routes. Opening it during an exercise pauses the local timer. It does not depend on a language-model response or classifier.

## Architecture and model contribution

- Vue owns the monotonic browser timer, one-action exercise screen, animation, pause/stop controls, static crisis-support fallback, completion feedback, and history view.
- FastAPI owns typed session, reflection, conversation, support, and personalization contracts.
- `MentalHealthRepository` owns `skill_sessions`, `conversations`, and `messages` in the existing local SQLite database. Deleting a session cascades to its conversation.
- `ReflectionService` uses the OpenAI Responses API with strict JSON Schema when `OPENAI_API_KEY` is configured. It limits the model to one short `reflection` string and does not send the model into the timed exercise path.
- With no API key, the same endpoint returns clearly labeled mocked copy. Any HTTP, refusal, parsing, timeout, or validation failure returns deterministic fallback copy while preserving the saved session.

The live-model path follows the official OpenAI Structured Outputs pattern: the response uses a strict schema rather than relying on unvalidated JSON. The model cannot change timing, skill steps, support access, stored status, or next actions.

## Duration measurement

The application advances from `performance.now()` elapsed time rather than counting timer callbacks. Seven cycles contain 28 planned inhale seconds and 42 planned exhale seconds, totaling 70 active seconds. Paused time and time spent in crisis support do not advance the active timer. Setup, feedback, reflection latency, and history review occur outside the exercise measure.

## Failure and interruption evidence

| Case | Expected | Observed |
| --- | --- | --- |
| Finish early | Save an honest `stopped` status with elapsed active time and completed cycles. | Live browser check saved `stopped`, 4 seconds, and 0/7 cycles. |
| Pause | Stop advancing the local active timer and keep finish/support controls. | Live browser state changed to `Paused`, changed the action to `Continue`, and kept `Finish now` and `Crisis support`. |
| Model unavailable | Preserve session and show fallback or mocked response. | No key was configured; the browser displayed a labeled mocked response and history retained the stopped session. Automated failure test retained a completed session with `model_status=fallback`. |
| Reflection requested too early | Reject the request. | Mocked API scenario returned HTTP 409 before session completion/stopping. |
| Invalid completed-cycle count | Do not claim completion. | Mocked API scenario returned HTTP 400 unless all seven cycles were supplied. |
| Crisis access during flow | Remain independently reachable. | Browser checks opened the support modal from the permission screen; an automated check succeeded even when the reflection service was removed. |

## Verification

- Backend: **38 passed** in 2.56 seconds on December 13, 2026, including all prior travel tests and 22 mental-health tests.
- Frontend: `npm run build` passed with Vite 8.2.2.
- Frontend: `npm run lint` passed with Oxlint and ESLint.
- Live browser: landing, permission, timed inhale cue, crisis-support modal with automatic pause, explicit return to the paused exercise, voluntary stop, labeled mocked reflection, and the persisted stopped-session history were observed on localhost on December 13, 2026.

## Honest limitations

No `OPENAI_API_KEY` was configured, so the live browser demonstration used the labeled mocked response. The live Responses API path is implemented but was not exercised in this environment. A full 70-second browser completion was not waited through during the handoff check; its fixed plan and completed-state validation are covered deterministically by backend tests. The prototype is not clinically evaluated and must not be offered as mental-health support.

