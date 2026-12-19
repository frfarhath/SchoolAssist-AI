# SchoolAssist AI Evaluation

This directory contains the frozen school-policy source corpus, reviewed golden
benchmarks, executable dataset copies, split manifests and generated reports.

## Canonical layout

- `documents/source_documents/`: the 15 original policy PDFs; these are authoritative.
- `documents/extracted_text/`: page-aligned text extractions used for inspection.
- `documents/manifest.json`: source hashes and extraction metadata.
- `benchmark_reference/`: source-audited annotation package and review documentation.
- `datasets/retrieval/retrieval_golden.jsonl`: executable copy of the 30 retrieval cases.
- `datasets/answers/answer_golden.jsonl`: executable copy of the 30 answer cases.
- `datasets/agentic/workflow_scenarios.jsonl`: executable copy of the 25 candidate workflow cases.
- `datasets/application/application_scenarios.jsonl`: API authentication and authorization scenarios.
- `splits/development.json`, `splits/validation.json`, `splits/test.json`: canonical case-ID manifests.
- `splits/train.json`: backward-compatible alias of the development manifest.
- `reports/`: generated JSON and Markdown evaluation reports.

The files in `benchmark_reference/` are retained as the reviewed source package.
The corresponding JSONL files in `datasets/` are the copies loaded by the CLI.
Do not replace the stable RIS document IDs with database-generated document IDs.

## Dataset and split policy

Retrieval and answer benchmarks each contain 30 cases (18 development, 6 validation,
6 held-out test). Workflow candidates contain 25 cases (15 development, 5 validation,
5 test). Splits are grouped by `canonical_rule_group` to avoid leakage between
paraphrases of the same policy rule.

The retrieval relevance unit is the unique original PDF page, identified as
`RIS-DOC-ID:pN`. Runtime chunks are mapped through their `source_file` metadata and
`benchmark_reference/document_register.csv`; chunk IDs are not stable gold labels.

Unanswerable questions are not assigned artificial zero retrieval recall. Their
abstention behaviour is evaluated separately.

## Run from the repository root

Install the project and development dependencies once:

```powershell
uv sync --frozen --group dev
```

Validate all datasets, PDF references and split manifests (no API key required):

```powershell
uv run python evaluation/scripts/run_benchmarks.py validate
```

Run the development retrieval benchmark against the local Chroma collection:

```powershell
uv run python evaluation/scripts/run_benchmarks.py retrieval --split development
```

Run answer evaluation using the configured Groq model:

```powershell
uv run python evaluation/scripts/run_benchmarks.py answers --split development
```

Enable the optional LLM rubric judge (uses additional model calls and must be
human-adjudicated):

```powershell
uv run python evaluation/scripts/run_benchmarks.py answers --split validation --llm-judge
```

Run the Agentic RAG workflow trace benchmark:

```powershell
uv run python evaluation/scripts/run_benchmarks.py agentic --split development
```

Run all three model-backed benchmarks sequentially:

```powershell
uv run python evaluation/scripts/run_benchmarks.py all --split development
```

Use `--split validation` while tuning and `--split test` only for final,
held-out reporting. Do not tune prompts, retrieval settings or workflow logic
against the held-out test results.

## Interpreting results

- Retrieval reports page-level Precision@5, Recall@5, MRR, nDCG@5 and evidence
  passage token coverage. The overlap score is a screening signal, not semantic proof.
- Answer reports deterministic required-fact lexical coverage, citation precision
  and recall, and abstention safety gates. Use `--llm-judge` for rubric scores of
  correctness, faithfulness, relevancy and completeness; model scores still require
  human adjudication, especially for numeric rules, exceptions and safeguarding.
- Agentic reports validate observed workflow traces against transitions in the
  implemented LangGraph. The 25 scenarios are reviewed candidates: semantic
  decision accuracy, external-tool selection and HITL correctness are not claimed
  until each candidate is explicitly mapped to implemented state and behaviour.
- Application scenarios are specifications for the session-authenticated API.
  Supply observed HTTP statuses as a JSON object keyed by scenario ID to the
  `application --observations` command. This runner does not make live API calls.

Generated reports include dataset split, run timestamp, model metadata where
available, aggregate metrics and per-case results. Review the original PDF whenever
a table, exception, condition or source-page relationship is material.

## Ground-truth and privacy requirements

Every policy answer must be checked against the authoritative source document. Record the document ID, original PDF page number, section and supporting evidence. Do not invent policy rules or evidence.

Do not include real student personal information in benchmark data. Agentic scenarios must reflect implemented workflow behaviour and available tools. Application security scenarios must test actual API permissions and ownership boundaries.
