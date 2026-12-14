# Assignment 3.1 research and design: Steady

## Product boundary and chosen skill

**Steady** is a localhost coursework prototype that guides a fictional user through paced breathing: inhale for four seconds and exhale for six seconds. It is not therapy, does not diagnose, and does not imply that anyone is monitoring the user. All evaluation will use fictional scenarios.

The first working scope will support one skill well rather than offer a library: seven 10-second breathing cycles (70 seconds total). Entry and setup time are reported separately. The user may pause, stop, leave, or open crisis-support information at any time; those user-controlled intervals are not counted as planned exercise time.

The main flow is shown in [the flow diagram](assignment-3-1-flow.svg).

## Main experience

1. **Landing:** A quiet page says what the prototype is and is not. The primary action is `Start paced breathing`; secondary actions are `View history` and the persistently visible `Crisis support` link.
2. **Permission screen:** One short screen explains the 4-in/6-out rhythm, the planned 70-second duration, and that stopping has no penalty. Actions are `Begin`, `Choose another time`, and `Crisis support`.
3. **Exercise:** Exactly one current instruction is prominent: `Breathe in` or `Breathe out`. A restrained expanding/contracting circle and numeric count carry the pace. Controls remain `Pause`, `Stop`, and `Crisis support`. The UI does not ask the user to type, rate distress, or disclose feelings.
4. **Pause/stop:** Pausing freezes the local timer. Stopping opens a neutral confirmation with `Finish now` and `Keep going`; it never warns about lost progress. A stopped session is saved honestly as `stopped`, with elapsed active seconds and completed cycles.
5. **Completion:** The application records completion before any model call. The user can select `A little steadier`, `About the same`, `Less comfortable`, or `Skip`. A model-generated reflection is optional; the deterministic fallback is: `Thanks for checking in. You can finish here or choose what happens next.`
6. **Next choice:** The application offers `Do this again`, `Finish`, and `View history`. It does not automatically route the user into another exercise.
7. **History:** A low-detail list shows date/time, completed or stopped status, active duration, cycles, and optional feedback. Individual sessions can be deleted. Conversation text is separated from session facts.

## Timing model

The intended sequence is seven cycles:

| Segment | Duration | Repetitions | Planned total |
| --- | ---: | ---: | ---: |
| Inhale | 4 seconds | 7 | 28 seconds |
| Exhale | 6 seconds | 7 | 42 seconds |
| **Exercise total** |  |  | **70 seconds** |

The timer begins when the first `Breathe in` instruction appears and ends when the seventh exhale finishes. The implementation will use monotonic elapsed time rather than assuming animation callbacks fire exactly on schedule. Rendering and state transitions must add no planned delay. Setup, optional feedback, model latency, user pauses, and time spent viewing crisis information are measured separately. This satisfies R1 while leaving a 20-second margin below the 90-second limit.

## Research findings translated into decisions

| Finding | Design decision | Tradeoff or verification question |
| --- | --- | --- |
| R1: longer than 90-100 seconds loses people | The planned exercise is 70 seconds and its duration is disclosed before entry. | Seven cycles are easy to measure but may feel too short; test comprehension and pacing, not clinical effect. |
| R2: crisis access must be frictionless | `Crisis support` is a stable header action on every screen and opens static, locally controlled information. | It uses screen space, but safety access takes priority over visual purity. |
| R3: permission to stop | Permission is stated before entry; pause and stop remain visible; stopped sessions have no penalty language. | Saving a stopped record may feel judgmental, so history labels it neutrally and permits deletion. |
| R4: user controls the journey | No distress classifier or forced routing. After every endpoint, the user chooses repeat, history, or finish. | Fewer automatic recommendations means less apparent personalization but preserves agency. |
| D1: progressive interface contraction | The exercise screen removes navigation, history, feedback, and chat, leaving the cue and three controls. Contraction is based on entering the exercise, not inferred distress. | The app does not claim to detect rising distress. The user can exit the contracted view at any time. |
| D2: one atomic skill at a time | Only the current inhale or exhale action is emphasized. No dashboard or chat appears during the exercise. | A preview explains the rhythm so the changing screen is not surprising. |
| D3: minimize emotional cost | No required typing, distress score, camera, microphone, or personal disclosure. Feedback is optional and selectable. | Less input limits personalization; the app favors lower burden. |
| D4: persistently visible safety | Safety information is rendered by Vue from static application content and does not depend on the model, API success, or a classifier. | A browser/offline check must prove it remains available during model failure. |
| D5: personalization without configuration burden | The landing page may offer `Use my usual skill` only after prior completed use; the only v1 pace is the approved 4/6 sequence. History may surface `Last used` without auto-starting. | Avoids a preferences form. The user can ignore history and always start fresh. |
| D6: low-stimulus, non-judgmental language | Muted colors, no celebratory confetti, no streaks, no clinical labels, minimal motion, and neutral completion/stopping copy. | Motion is necessary for pacing, so reduced-motion mode retains the numeric count and phase label without scaling animation. |

The strongest compromise is between D5 and R4: saved history can shorten a later choice, but the application never auto-starts or silently changes the skill. Personalization is a visible suggestion that the user can reject.

## Model role and limits

The model is **not** in the timed exercise path. Vue and FastAPI own the approved skill sequence, timer state, safety link, persistence, and allowed actions. After completion or stopping, the user may request a reflection based only on structured session facts and their optional feedback choice.

The server prompt will:

- identify the product as a coursework skills prototype;
- allow at most two short, neutral sentences;
- prohibit diagnosis, therapy claims, invented breathing instructions, urgency judgments, and claims of monitoring;
- ask the model to acknowledge the selected feedback without interpreting it;
- direct the model to offer only application-controlled next actions supplied in the prompt;
- return a typed JSON object such as `{ "reflection": "..." }`.

FastAPI will apply a short timeout, validate the response length and shape, and use deterministic fallback copy on timeout, malformed output, or provider failure. Crisis-related text will not be classified in v1 because the core flow requires no free text. If optional chat is added later, crisis-related input will still never be the sole route to safety information.

## Proposed data model

SQLite will store application facts; no provider API key or hidden prompt content is sent to Vue.

| Table | Important fields | Purpose and retention choice |
| --- | --- | --- |
| `skill_sessions` | `id`, `skill`, `started_at`, `ended_at`, `status`, `active_seconds`, `completed_cycles`, `feedback`, `model_status` | Supports honest history, duration checks, and lightweight suggestions. `status` is `completed` or `stopped`; feedback is nullable. |
| `conversations` | `id`, `session_id`, `created_at` | Groups optional post-session model exchanges. A session can exist without a conversation. |
| `messages` | `id`, `conversation_id`, `role`, `content`, `created_at` | Preserves the optional exchange for review. System prompts are versioned in code, not stored as user messages. |
| `app_events` (development only) | `id`, `session_id`, `event_type`, `elapsed_ms`, `created_at` | Measures deterministic timing and failure behavior during coursework testing; exclude sensitive free text. |

No name, diagnosis, location, contact information, microphone input, or crisis inference is required. History will include deletion controls. Before implementation, the retention behavior must be made explicit: either delete associated conversation/events with a session or provide separate deletion choices.

## Proposed API contracts

- `POST /api/skills/paced-breathing/sessions` creates a session and returns the fixed phase plan and session ID.
- `PATCH /api/skill-sessions/{id}` records `completed` or `stopped`, measured active time, cycles, and optional feedback.
- `GET /api/skill-sessions` returns a typed, newest-first history summary.
- `DELETE /api/skill-sessions/{id}` removes a session according to the documented retention rule.
- `POST /api/skill-sessions/{id}/reflection` requests the optional constrained model response; failure returns fallback content without changing the saved session.
- `GET /api/support` returns the same application-owned support content available in the frontend bundle, allowing a consistency check without making access depend on this request.

Pydantic request and response models will define each contract. The existing travel routes will remain untouched while Assignment 3 is developed in focused modules; the final project structure decision is listed below.

## Failure and safety behavior

- Model unavailable, slow, or malformed: the session is already saved; fallback copy and all next actions remain available.
- Backend unavailable during exercise: the browser continues the fixed local sequence and queues one bounded save retry. It clearly reports if the record was not saved.
- Page refresh or tab close: no claim of completion is made. If a started record exists, it becomes `stopped` only when the server has evidence; otherwise the incomplete local attempt is not fabricated in history.
- Reduced motion: replace scale animation with static phase label, high-contrast count, and progress text.
- Crisis-support route: always visible, keyboard reachable, and application owned. It will say to contact local emergency services for immediate danger and link to vetted support information; exact wording and region handling remain an implementation question.

## Reuse from RoamReady

The project can reuse its Vue Composition API request/state patterns, FastAPI dependency injection, explicit Pydantic response models, SQLite repository transactions, mocked API tests, loading/error/empty states, and setup scripts. It should not reuse travel language, tables, visual density, or the single large Vue component. Assignment 3 work should be split into focused components and a separate mental-health repository module.

## Alternatives considered

- **5-4-3-2-1 grounding:** rejected for v1 because even optional capture of 15 observations adds reading and input burden during distress (D3).
- **One-minute cognitive reframe:** rejected for v1 because it requires disclosure and cognitive effort and risks the model drifting into therapeutic advice.
- **STOP:** viable and low technology risk, but paced breathing gives the interface a meaningful, measurable timing contribution while preserving the approved steps.
- **Model-led live coaching:** rejected because latency and variable output would enter the timed safety-critical sequence and conflict with D2 and the required fixed skill steps.
- **Automatic distress detection:** rejected because the study does not establish a reliable detector and silent routing would weaken R4.

## Questions to resolve before Part 3.2

1. What exact crisis-support text and links meet course expectations while avoiding a false promise of monitoring or universal geographic coverage?
2. Should a stopped session appear in history by default, or only if the user explicitly chooses to save it?
3. Should deleting a session cascade to its optional conversation and development events?
4. Is seven cycles comfortable with the chosen visual cue and reduced-motion alternative in the target browser?
5. Is an optional model reflection sufficiently useful, or should the later model contribution be a constrained history summary instead?
6. Should Assignment 3 replace the travel landing page or live under a separate frontend route during development?

## Part 3.2 acceptance checks derived from this design

- A fresh user can complete seven 4/6 cycles with a measured planned duration no greater than 90 seconds.
- Pause and stop work at every phase and never produce penalty language.
- Crisis-support information remains reachable from landing, permission, exercise, pause, completion, history, and model-error states.
- A completed or stopped session persists in SQLite with honest status and timing.
- A failed model request leaves saved state and next actions intact and displays deterministic fallback copy.
- Reduced-motion mode provides an understandable non-scaling pacing cue.

