# Final implementation report - Topic 5: Generative AI in Code

## Summary
The project demonstrates Pydantic schema-constrained release-note generation, a bounded validation/repair loop, retrieval-grounded note generation with citation checks, and code generation with pytest execution in a disposable Docker container.

## Local execution results reported
- 20 schema-valid release notes.
- 30 successful repair-loop generations (the earlier observed distribution was all first-attempt success; rerun current repair.py to record the deliberate invalid-first-response demonstration).
- 30 grounded notes; citations passed validation.
- 3/3 generated code samples passed in Docker, one pytest test per sample.
- Docker pytest 8.3.5 version check passed with networking disabled.

These results were reported by the developer from their local PowerShell session; this report does not claim an independent rerun in the report-generation environment.

## Task 4 status
The claim-review workbook has 101 claims exported for review, but labels and the before/after hallucination-rate comparison remain pending. Each claim must be compared with its cited source and labelled supported, unsupported, or contradicted. No rate or delta is claimed until this review is complete.

## Security
Generated test code runs in Docker with networking disabled, read-only root filesystem, read-only source mount, memory/CPU/process limits, dropped capabilities, and no-new-privileges. This reduces risk but is not a guarantee against every container escape or denial-of-service attack. Do not expose this as a public multi-tenant code execution service.

## Next steps
1. Complete the 101 claim labels.
2. Run a held-out before/after evaluation after one documented mitigation.
3. Rerun repair.py and save traces/repair_trace.json.
4. Rerun the assessment and commit generated outputs/traces after checking for secrets.
5. Record the required Loom/YouTube video.
