# Assignment 3.1 - Research and Design

Repository: <https://github.com/bvnfl/Part-1>

Submission commit: <https://github.com/bvnfl/Part-1/commit/c2fff9cf8fc0c6e10d001787b8797055f38a7a4c>

## Proposed application

Steady is a localhost coursework prototype for one paced-breathing skill: inhale for four seconds and exhale for six seconds over seven cycles. The guided portion is planned for 70 seconds, leaving margin under the assignment's 90-second limit. It is not therapy, does not diagnose, and will be evaluated only with fictional scenarios.

The complete design note explains the [main experience, model boundary, proposed SQLite data, API contracts, alternatives, failure behavior, and unresolved questions](../../docs/assignment-3-1-design.md). The [flow diagram](../../docs/assignment-3-1-flow.svg) shows the user-controlled journey and the safety affordance that remains available throughout.

## Research-grounded decisions

- **R1:** Seven 4/6 cycles produce a planned 70-second exercise. Setup, voluntary pauses, model latency, and support viewing are measured separately.
- **R2 and D4:** Crisis-support information is an always-visible, application-owned route. It does not depend on a model response, classifier, or successful backend request.
- **R3 and R4:** The user is told that stopping has no penalty and can pause, stop, repeat, view history, or finish. The application does not infer distress or force the next step.
- **D1 and D2:** Entering an exercise - not inferred distress - contracts the interface to one current breathing cue plus pause, stop, and safety controls.
- **D3:** The timed flow requires no typing, rating, camera, microphone, or emotional disclosure. Post-session feedback has three neutral choices and a skip option.
- **D5:** Saved use can surface the usual skill without a setup form, but it never auto-starts or removes other choices.
- **D6:** The design uses neutral language, muted color, no streaks or celebration, and a reduced-motion numeric pacing alternative.

The main tradeoff is that lower input burden produces less personalization. The proposal favors user control and low emotional cost: history can shorten a later choice, but cannot silently route or start the user.

## Model and data

Vue and FastAPI, not the language model, own the fixed skill steps, timer, safety route, persistence, and exit controls. After a session is saved, the user may request a two-sentence reflection based on structured session facts and an optional feedback choice. FastAPI validates the typed response and shows deterministic fallback copy on timeout, provider failure, or malformed output. The model cannot invent exercises, diagnose, assess urgency, or claim that anyone is monitoring the user.

The proposed SQLite design separates `skill_sessions`, optional `conversations` and `messages`, and development-only timing events. It stores status, active duration, completed cycles, and optional feedback, but no name, diagnosis, location, contact information, microphone data, or inferred crisis state. History is reviewable and deletable.

## Reuse and implementation scope

The project will reuse RoamReady's Vue Composition API state patterns, FastAPI dependency injection, Pydantic contracts, SQLite transactions, mocked tests, and explicit loading/error/empty states. It will not reuse the travel domain, visual density, or large single-component structure. A working Assignment 3 application is intentionally not claimed at this milestone.

## Verification evidence

| Check | Expected | Observed |
| --- | --- | --- |
| Assignment brief review | Part 3.1 includes an implementable experience, flow, model role, stored data, R/D links, personalization/control, and open questions. | Each required topic appears in the linked design note and flow. |
| Planned duration calculation | Guided exercise is no more than 90 seconds. | `7 × (4 + 6) = 70` planned active seconds; measurement boundaries are documented. |
| Safety dependency review | Crisis access does not depend on the model or classifier. | Safety content is specified as persistent application UI with a static fallback; the model is outside the exercise path. |
| Scope review | 3.1 does not claim a working app. | Deliverables are design and submission documentation only; Part 3.2 acceptance checks are clearly labeled as future work. |
| Flow asset review | Main branches and persistent safety are legible. | SVG includes landing, permission, exercise, pause/stop, feedback, model fallback, next choice, and the persistent safety band. |

No live mental-health interaction or clinical-effectiveness test was conducted. No real person in distress was involved.

## Unresolved before Part 3.2

The main open items are the exact crisis-support wording and region handling, whether stopped sessions are saved by default, deletion/cascade behavior, browser comfort of seven cycles and reduced motion, the best constrained model contribution, and whether the new experience replaces the travel landing page or uses a separate route during development.

## AI-use and evidence

Tool and model roles are disclosed in [AI-USE.md](../../AI-USE.md). The curated prompt/evidence log includes this milestone and a revised extraction approach in [selected-prompts.md](../selected-prompts.md).

