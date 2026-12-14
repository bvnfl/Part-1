# Assignment 3.1 - Research and Design

Repository: <https://github.com/bvnfl/Part-1>

Submission commit: <https://github.com/bvnfl/Part-1/commit/c2fff9cf8fc0c6e10d001787b8797055f38a7a4c>

Steady was proposed as a localhost coursework prototype for seven paced-breathing cycles: inhale for four seconds and exhale for six seconds, for 70 planned active seconds. It is not therapy, diagnosis, monitoring, or emergency support, and all evaluation uses fictional scenarios.

The [complete design report](report.md) contains the research-grounded decisions, model boundary, proposed data, reuse plan, verification evidence, and unresolved questions. The supporting [design note](../../docs/assignment-3-1-design.md) and [experience flow](../../docs/assignment-3-1-flow.svg) connect the main choices to R1-R4 and D1-D6.

The design places Vue and FastAPI, rather than the model, in control of fixed skill steps, timing, persistence, exits, and crisis-support access. Personalization is based on visible saved history and never auto-starts or silently changes the exercise.

Part 3.1 was design-only; implementation and evaluation results are documented separately in [Part 3.2](../part-3-2/README.md) and [Part 3.3](../part-3-3/README.md).
