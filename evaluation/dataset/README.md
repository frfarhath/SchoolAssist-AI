# SchoolAssist AI — Policy Benchmark Package 2026.1

This package is designed for the current `frfarhath/SchoolAssist-AI` evaluation implementation in `backend/app/evaluation/`.

## Included

- 15 source PDFs split from the supplied 96-page combined collection.
- SHA-256 manifest and extracted page text for each source PDF.
- Stable document register using RIS document IDs.
- 60 retrieval cases and 60 answer-quality cases (36 development / 12 validation / 12 held-out test).
- 40 agentic workflow scenarios (24 development / 8 validation / 8 held-out test).
- 50 application/security scenarios with an observations template.
- Split manifests and a CLI wrapper.

## Source PDFs

The 15 PDFs are in `documents/source_documents/`. Keep these files there and preserve their filenames. The runner maps retrieved `source_file` metadata to stable RIS document IDs using `benchmark_reference/document_register.csv`.

Page references are **page numbers within each individual PDF**, not page numbers in the combined collection. The PDFs are split without dropping their cover or contents pages, so their page numbering remains stable.

## Install into the repository

Extract this `dataset` directory under the repository's `evaluation/` directory. The expected layout is:

```text
evaluation/
  dataset/
    benchmark_reference/document_register.csv
    documents/source_documents/*.pdf
    documents/extracted_text/*.txt
    documents/manifest.json
    datasets/retrieval/retrieval_golden.jsonl
    datasets/answers/answer_golden.jsonl
    datasets/agentic/workflow_scenarios.jsonl
    datasets/application/application_scenarios.jsonl
    splits/*.json
    scripts/run_benchmarks.py
    reports/
```

## Commands (PowerShell, from repository root)

```powershell
uv sync --frozen --group dev
uv run python evaluation/dataset/scripts/run_benchmarks.py validate --root evaluation/dataset
uv run ruff check backend/app/evaluation evaluation/dataset/scripts
uv run pytest backend/tests/evaluation backend/tests/unit/test_evaluation_metrics.py -q
```

Ensure the local vector database contains the same 15 source PDFs before retrieval or answer runs. If necessary, use the application's administrator document-ingestion workflow to index the PDFs in `evaluation/dataset/documents/source_documents/`. Do not assume the committed Chroma collection is current.

```powershell
# Retrieval quality
uv run python evaluation/dataset/scripts/run_benchmarks.py retrieval --root evaluation/dataset --split development --top-k 5

# Answer quality (Groq API calls)
uv run python evaluation/dataset/scripts/run_benchmarks.py answers --root evaluation/dataset --split development

# Optional model-assisted answer rubric (additional model calls and cost)
uv run python evaluation/dataset/scripts/run_benchmarks.py answers --root evaluation/dataset --split development --llm-judge

# Agentic workflow (Groq API calls)
uv run python evaluation/dataset/scripts/run_benchmarks.py agentic --root evaluation/dataset --split development

# Validation split for tuning
uv run python evaluation/dataset/scripts/run_benchmarks.py all --root evaluation/dataset --split validation

# Final held-out reporting — run only after development/validation are finalized
uv run python evaluation/dataset/scripts/run_benchmarks.py all --root evaluation/dataset --split test
```

## Application security scenarios

The 50 scenarios describe API method/path, role, authentication state and expected HTTP status. The framework scores **observed** HTTP statuses; it does not execute the API requests itself.

1. Execute each scenario against an isolated test database and known test accounts.
2. Record the observed HTTP status for each scenario in `datasets/application/observations.json`.
3. Score the observations:

```powershell
uv run python evaluation/dataset/scripts/run_benchmarks.py application --root evaluation/dataset --observations evaluation/dataset/datasets/application/observations.json
```

The supplied `observations.template.json` contains null placeholders. Replace them with integer HTTP status codes; do not score the template unchanged.

## Interpretation and limitations

- Retrieval scores are page-level Precision@5, Recall@5, MRR and nDCG@5, plus evidence-passage overlap.
- Answer scores include required-fact lexical coverage, citation page precision/recall and abstention safety checks. Lexical coverage is a proxy, not semantic correctness.
- Agentic scores validate observed graph traces and expose expected scenario decisions for human adjudication. A valid trace does not prove that the policy decision is correct.
- Application scores compare actual observed HTTP status codes with expected statuses. Scenarios marked with multiple accepted statuses are state-dependent and need reviewer notes.
- Sensitive safeguarding, medical and disciplinary scenarios must be judged by an authorized human. The benchmark never authorizes the AI to make those decisions.
- The cases are source-grounded benchmark candidates generated from the supplied policy collection. Review the individual evidence labels and expected answers before using scores as publication-grade claims.
- The 5 unanswerable questions represent known gaps: exact street address, full holiday calendar, club-by-club meeting dates, external Level 4 review agency, and payment processor.

## Versioning

Dataset version: `2026.1`
Source collection: Royal International School Policy Collection
Academic year: 2026–2027
Combined source: 96 pages; 15 policy PDFs
