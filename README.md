# Topic 5 - Generative AI in Code

A Python assessment project covering structured generation, bounded validation repair, retrieval-grounded output, hallucination review, and safe execution of generated Python tests in Docker.

## Implemented stages
- Pydantic v2 schema-constrained release-note generation.
- A generate -> validate -> repair loop with a maximum of three attempts and validation feedback in traces.
- Embedding-based top-k retrieval over the included synthetic product-document corpus.
- Citation membership validation; unknown or unretrieved IDs are hard failures.
- Claim-level hallucination review workbook generator.
- Code generation for three Python functions with pytest execution in a network-disabled Docker container.

## Setup (PowerShell)
Create and activate a virtual environment, install pinned requirements, copy .env.example to .env, and set OPENAI_API_KEY locally. Never commit .env or credentials.

## Run
python schema_gen.py
python repair.py
python grounding.py
python hallucination.py
docker build -f Dockerfile.sandbox -t topic5-codegen-sandbox .
python codegen_selfcheck.py
python -m pytest -q

Docker Desktop with the Linux engine must be running. The sandbox disables networking, makes the root filesystem and source mount read-only, applies resource limits, drops Linux capabilities, and enables no-new-privileges. These are defense-in-depth controls, not a complete security guarantee for hostile multi-tenant workloads.

## Evaluation transparency
Local console results reported by the developer: 20 schema-valid notes; 30 successful repair generations; 30 grounded notes with citation validation passing; and 3/3 generated code samples passing (one pytest test per sample). The claim-review workbook exports 101 claims, but labels and the before/after hallucination comparison remain pending. Do not claim a hallucination rate until the claims are reviewed against their exact source chunks. Rerun repair.py to capture the deliberate invalid-first-response demonstration in the current version.

See REPORT.md for implementation details, execution evidence, limitations, and finalization steps. The hosted documentation page is not a public code execution API. A Loom/YouTube demonstration remains a separate assessment deliverable.
