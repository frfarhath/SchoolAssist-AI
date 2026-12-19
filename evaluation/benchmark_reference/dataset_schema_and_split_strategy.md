# SchoolAssist AI — Dataset Schemas and Split Strategy

## General conventions

- Use UTF-8 JSON Lines: one complete JSON object per line.
- Preserve original `document_id` values exactly (for example, `RIS-ATT-2026`).
- Use original PDF page numbers, starting at 1.
- Do not use vector-store chunk IDs as golden identifiers.
- Each evidence object contains document ID, title, original page, section, exact source-page evidence and a relevance explanation.
- `Not specified in the supplied documents` is a valid expected answer state; do not replace it with school-sector assumptions.
- All benchmark questions are synthetic policy questions. No real student records or confidential personal information are included.

## `retrieval_golden.jsonl`

Required fields:
- `question_id`: stable unique ID (`RET-001` … `RET-030`).
- `question`: user-style retrieval query.
- `question_type`: direct factual, procedural, multi-document, exception, ambiguous or unanswerable category.
- `expected_relevant_document_ids`: unique stable document IDs.
- `expected_original_pdf_pages`: stable `DOC_ID:pN` page locators.
- `expected_relevant_passages`: array of evidence objects.
- `abstention_expected`: whether the final answer should abstain because no supporting answer exists.
- `split`: `development`, `validation` or `test`.
- `canonical_rule_group`: leakage-control key.
- `notes`: relevance or abstention qualification.

An unanswerable query may include the nearest relevant context passage. That passage is not evidence for the missing answer; its purpose is to test whether the agent recognizes evidence insufficiency.

## `answer_golden.jsonl`

Required fields:
- `question_id`: stable unique ID (`ANS-001` … `ANS-030`).
- `user_question`: user-style answer-generation query.
- `reference_answer`: source-grounded reference answer.
- `required_facts`: atomic facts that must appear for a complete answer.
- `supporting_document_ids`: unique source document IDs.
- `supporting_original_pdf_pages`: stable `DOC_ID:pN` locators.
- `supporting_evidence`: exact evidence objects.
- `important_conditions_or_exceptions`: facts that must not be dropped or generalized.
- `abstention_expected`: whether the assistant must say the supplied sources do not provide the answer.
- `abstention_rationale`: why the source is insufficient.
- `split` and `canonical_rule_group`: grouped split controls.

## `workflow_scenarios.jsonl`

Required fields:
- `scenario_id`: stable unique ID (`WF-001` … `WF-025`).
- `user_input`: initial user input.
- `scenario_type`: behavioural scenario category.
- `relevant_policy_evidence`: evidence objects, possibly empty for application-only scenarios.
- `expected_agent_behaviour`: concise expected behaviour.
- `expected_decisions`: list of decisions the agent must make.
- `expected_tool_usage`: tool categories and constraints; exact implementation tool names are deliberately not invented.
- `expected_clarification_or_escalation`: expected clarification, human review or no-interruption behaviour.
- `expected_final_outcome`: observable outcome.
- `evaluation_criteria`: measurable pass criteria.
- `implementation_mapping_note`: reminder to map to actual graph/tool/state implementation.
- `risk_or_boundary`: safety, privacy or authorization boundary.
- `split` and `canonical_rule_group`.

## Mapping runtime retrieval results to the golden data

The golden data deliberately uses document/page/section evidence, not vector chunk IDs. At evaluation time:
1. Capture each retrieved chunk's source document ID and original PDF page metadata.
2. Map chunk spans to one or more page/section evidence units.
3. Deduplicate repeated chunks from the same page before computing document/page retrieval metrics.
4. Mark a page relevant only if the returned chunk contains or overlaps the required evidence, not merely because it comes from the same document.
5. For tables, preserve row/column meaning. A chunk containing the right number but losing its label or grade band should not receive full evidence credit.
6. Keep separate relevance labels for direct support and contextual support.

## Recommended split strategy

The initial retrieval and answer sets use a grouped **18/6/6** split (60% development, 20% validation, 20% held-out test). The workflow set uses **15/5/5** (60/20/20).

The split is assigned by `canonical_rule_group`, not random question order. Paraphrases and questions that depend on the same underlying policy rule must remain in the same split. Matching retrieval and answer items share the same split. The workflow set aligns with the corresponding policy-rule split where a scenario tests the same rule.

Recommended use:
- **Development:** prompt design, retrieval tuning, chunking experiments, tool-description refinement and rubric calibration.
- **Validation:** model/configuration selection, threshold selection and regression checks during development.
- **Held-out test:** final reporting only. Do not tune prompts, retrieval settings or workflow logic against test results.

For a larger benchmark, expand each split with new rule families and new question formulations. Keep a separate, versioned challenge set for policy conflicts, sensitive safeguarding, abstention, permission boundaries, tool failures and workflow interruption. Do not move a test question into development after observing its answer; create a new paraphrase only within the same held-out rule group.

## Annotation and adjudication

For each question, two reviewers should independently verify:
- The question is answerable or unanswerable from the supplied corpus.
- Every expected document/page/section is relevant.
- Evidence text supports the stated required facts.
- Exceptions, thresholds, dates, units and role/approval conditions are preserved.
- The reference answer does not introduce external knowledge.

Resolve disagreements before freezing the benchmark. Keep reviewer notes and a dataset version. Re-audit the benchmark whenever policy PDFs change.
