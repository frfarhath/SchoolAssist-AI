# SchoolAssist AI Evaluation

Phase 9 provides deterministic offline evaluation utilities and
privacy-conscious execution telemetry.

## 1. Evaluation dataset

Datasets are JSON files validated by `EvaluationDataset` and
`EvaluationCase`.

Example structure (illustrative template only):

```json
{
  "name": "school-policy-evaluation",
  "version": "1.0",
  "cases": [
    {
      "case_id": "policy-question-001",
      "question": "REPLACE_WITH_A_REVIEWED_SCHOOL_POLICY_QUESTION",
      "expected_relevant_chunk_ids": [
        "REPLACE_WITH_AN_ACTUAL_INDEXED_CHUNK_ID"
      ],
      "expected_insufficient_evidence": false,
      "expected_answer_keywords": [
        "REPLACE_WITH_EXPECTED_TERMS"
      ]
    },
    {
      "case_id": "insufficient-evidence-001",
      "question": "REPLACE_WITH_A_QUESTION_NOT_ANSWERABLE_FROM_THE_INDEX",
      "expected_relevant_chunk_ids": [],
      "expected_insufficient_evidence": true,
      "expected_answer_keywords": []
    }
  ]
}
```

Replace all placeholders with reviewed questions, actual chunk IDs from
the indexed corpus, and appropriate expected answers or abstention labels.
The example is not a ready-to-run benchmark.

Validation rules:
- Dataset names and versions cannot be empty.
- A dataset must contain at least one case.
- Case IDs must be unique.
- Expected chunk IDs cannot be empty strings or duplicated within a case.
- Unexpected JSON fields are rejected.

Use stable chunk IDs from the corpus being evaluated. Re-ingestion,
re-chunking or changing the source documents may invalidate expected IDs.

## 2. Running an evaluation

Run commands from the repository root so `.env` is loaded from the
correct location.

First, ensure that:
- Dependencies are installed with `uv sync`.
- The vector store contains the documents being evaluated.
- The configured embedding model is available.
- `GROQ_API_KEY` is configured in the local `.env` file.
- The dataset contains reviewed questions and valid expected chunk IDs.

Example execution:

```python
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path("backend").resolve()))

from app.evaluation.runner import load_dataset, run_evaluation
from app.rag.factory import create_rag_service


async def main() -> None:
    dataset = load_dataset("backend/evaluation/datasets/my_dataset.json")

    service = create_rag_service()

    report = await run_evaluation(
        service=service,
        dataset=dataset,
        output_path="backend/evaluation/reports/latest.json",
    )

    print(f"Dataset: {report['dataset']}")
    print(f"Cases: {report['total_cases']}")
    print("Aggregate metrics:")
    for metric, value in report["metrics"].items():
        print(f"  {metric}: {value:.4f}")


if __name__ == "__main__":
    asyncio.run(main())
```

Save this as a local script or adapt it for your evaluation workflow.
For example, save it as `backend/evaluation/run_local.py` and execute:

```powershell
uv run python backend/evaluation/run_local.py
```

The evaluation runner uses the baseline `RAGService`: it retrieves
candidates, applies the configured minimum similarity threshold, and
generates an answer from the remaining evidence. It does not currently
evaluate the LangGraph agentic workflow.

Evaluations invoke the configured embedding and answer-generation
components. Real runs can therefore require model downloads and incur
LLM API usage and cost. Automated unit tests use fake services.

## 3. Metrics

### Retrieval metrics

- **Precision@K**: relevant retrieved chunks divided by K when K is
  explicitly supplied; otherwise relevant retrieved chunks divided by
  the number of retrieved chunks.
- **Recall@K**: relevant retrieved chunks divided by the number of
  expected relevant chunks.
- **Hit Rate@K**: 1 when at least one expected relevant chunk is
  retrieved, otherwise 0.
- **Mean Reciprocal Rank (MRR)**: reciprocal of the rank of the first
  relevant retrieved chunk, or 0 when no relevant chunk is retrieved.

The evaluation runner currently calculates retrieval metrics using
the retrieved results and does not pass an explicit K. The denominator
is therefore the number of retrieved chunks.

Cases without expected relevant chunk IDs receive zero-valued retrieval
metrics. Interpret these cases using their abstention and answer metrics
rather than treating retrieval recall as a meaningful measurement.

### Answer metrics

- **Citation validity**: proportion of cited chunk IDs that exist in the
  retrieved evidence.
- **Citation coverage**: proportion of retrieved chunk IDs represented
  in the valid citations.
- **Abstention accuracy**: whether actual insufficient-evidence behavior
  matches the dataset's expected insufficient-evidence label.
- **Answer keyword coverage**: proportion of expected keywords found
  as case-insensitive substrings in the generated answer.

Keyword coverage is a lexical proxy. It does not assess meaning,
paraphrases, factual correctness or completeness.

When a case has no expected keywords, its keyword coverage is zero.

### Aggregation

The report calculates arithmetic means of numeric metrics across cases
where each metric is present. Boolean fields and non-metric details are
excluded from aggregation.

Aggregate scores should be considered alongside individual case results.
A single average can hide failures on particular policy topics or
insufficient-evidence cases.

## 4. Evaluation report

The JSON report contains:
- Dataset name and version.
- Total number of cases.
- Aggregate metrics.
- Per-case metrics.
- Retrieved chunk IDs.
- Cited chunk IDs.
- Actual insufficient-evidence outcome.

The output directory is created automatically when saving a report.
Do not commit generated reports containing sensitive student or
school information.

## 5. Observability

The application emits structured JSON log events for baseline RAG and
agentic workflow execution.

Current telemetry includes:
- Execution duration.
- Candidate and evidence counts.
- Retry count and retrieval attempts.
- Confidence where available.
- Completion, insufficient-evidence and failure outcomes.
- Sanitized exception type names.

The telemetry logger uses an allowlist. It does not accept arbitrary
question text, retrieved content, answer text, API keys or other
unapproved attributes.

Logs are application logs, not a centralized monitoring platform.
Production deployments may later integrate a metrics backend,
distributed tracing and centralized log aggregation.

## 6. Limitations

- Retrieval metrics depend on the quality of expected chunk labels.
- Citation validity does not prove that a citation supports a claim.
- Keyword coverage does not establish semantic correctness.
- Abstention accuracy depends on reliable expected labels.
- Chunk IDs may change when documents are re-ingested or re-chunked.
- Aggregate metrics can conceal individual case failures.
- Evaluation currently targets baseline RAG, not the agentic workflow.
- Structured logs are not a substitute for centralized observability.

Use reviewed, representative school-policy examples and inspect
individual failures before drawing conclusions about system quality.
