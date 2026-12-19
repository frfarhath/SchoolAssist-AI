# SchoolAssist AI Evaluation Package

This package contains a source-audited policy knowledge inventory and initial Agentic RAG benchmark for the supplied Royal International School 2026–2027 policy corpus.

## Files
- `document_extraction_quality_report.md` — extraction and page alignment audit.
- `document_register.csv` — stable source document register and manifest hashes.
- `policy_knowledge_inventory.csv` — rule/procedure evidence records with source page, section, roles, conditions and related policies.
- `policy_knowledge_inventory.md` — readable policy-by-policy inventory summary.
- `cross_document_relationships.csv` — 39 cross-policy dependencies.
- `retrieval_golden.jsonl` — 30 retrieval questions.
- `answer_golden.jsonl` — 30 answer-quality questions and reference answers.
- `workflow_scenarios.jsonl` — 25 candidate agentic workflow scenarios.
- `dataset_schema_and_split_strategy.md` — JSONL schemas and grouped split plan.
- `evaluation_metrics_methodology.md` — retrieval, answer, workflow and application scoring.
- `policy_ambiguities_and_gaps.csv` / `.md` — 30 ambiguity and missing-information observations.
- `final_report.md` — overall findings and recommended next phase.

## Important
The original PDFs remain the authority. JSONL evidence uses stable document IDs and original PDF page numbers, not vector chunk IDs. Workflow scenarios are candidates and must be mapped to the actual SchoolAssist AI tools, graph states, permissions and HITL implementation before execution. No application code is included or modified.
