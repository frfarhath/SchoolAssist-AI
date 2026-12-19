# SchoolAssist AI — Policy Knowledge Inventory and Agentic RAG Evaluation Preparation

**Source collection:** Royal International School Policy Documents  
**Academic year:** 2026–2027  
**Prepared:** 19 December 2026  
**Source basis:** 15 supplied original policy PDFs, corresponding TXT extractions and `manifest.json`.

## Executive summary

The supplied archive was opened and all 15 PDF/TXT pairs were inspected. The original PDFs total 96 pages. The TXT files preserve page boundaries and match independent text extraction from the PDFs page by page after whitespace normalization. All original PDF hashes match the manifest.

The source corpus supports an initial, traceable benchmark:
- 116 inventory records: 86 policy-specific rule/procedure entries and 30 separately identified repeated-boilerplate entries.
- 30 retrieval evaluation questions.
- 30 answer-quality questions with reference answers and atomic required facts.
- 25 candidate agentic workflow scenarios.
- 30 documented ambiguity/gap observations.
- 39 cross-document relationship records.

No application code was changed. No real student records or confidential personal data were used.

## Deliverables

1. **Document extraction quality report** — `document_extraction_quality_report.md`
2. **Policy knowledge inventory** — `policy_knowledge_inventory.csv` and `policy_knowledge_inventory.md`
3. **Retrieval evaluation dataset** — `retrieval_golden.jsonl` (30 questions)
4. **Answer-quality evaluation dataset** — `answer_golden.jsonl` (30 questions)
5. **Agentic workflow scenarios** — `workflow_scenarios.jsonl` (25 scenarios)
6. **Dataset schema documentation** — `dataset_schema_and_split_strategy.md`
7. **Development/validation/test strategy** — included in schema documentation and split fields in each JSONL record
8. **Evaluation metrics and scoring methodology** — `evaluation_metrics_methodology.md`
9. **Policy ambiguities and missing information** — `policy_ambiguities_and_gaps.csv`
10. **Final report** — this file

Supporting files:
- `document_register.csv`
- `cross_document_relationships.csv`

## Source audit conclusion

Extraction quality is PASS for text extraction and page alignment. The TXT files are consistent with the PDF text layers. Structured tables are represented in text, but plain-text conversion can weaken column relationships; retain table-aware representations for tuition, leave, grading, sanctions, AI tiers and emergency codes.

The repeated implementation and record-keeping boilerplate is part of the source PDFs. It is identified separately rather than being silently merged into policy-specific rules.

## Policy knowledge findings

The collection covers student life, attendance, leave, assessment, academic progression, conduct, discipline, safeguarding, staff responsibilities, admissions, fees, IT, transport, campus safety and parent engagement.

The inventory records source page, section, exact source-page evidence, rule explanation, roles, conditions/exceptions and related policies. For any point absent from the corpus, the inventory and answer dataset use the explicit absence state rather than general school knowledge.

The strongest cross-document reasoning clusters are:
- Attendance + leave + examination eligibility.
- Assessment + academic progression + attendance.
- Student conduct + disciplinary tiers + IT/transport restrictions.
- Safeguarding + health/emergency + staff/volunteer duties.
- Admissions + fees/deposits/refunds + transfer/residency.

## Dataset coverage

### Retrieval benchmark
The 30 questions include direct factual retrieval, targeted section lookup, multi-passage and multi-document reasoning, conditions/exceptions, procedural questions and an unanswerable transport-route question.

### Answer benchmark
The 30 questions include factual, procedural, numerical, multi-condition and cross-document questions. Reference answers are grounded in the supplied policy text. Required facts make scoring more robust than exact-string matching. An unanswerable route/stop/pickup question requires abstention.

### Workflow benchmark
The 25 scenarios cover direct lookup, multi-document reasoning, additional retrieval, clarification, abstention, apparent policy conflicts, safeguarding escalation, tool/retrieval failure, interruption/resumption, inappropriate tool selection, permission checks, sensitive data handling, multi-step calculations and unnecessary tool calls.

The workflow scenarios are candidates, not claims about the current implementation. Exact tool names, graph nodes, transitions, state fields and interruption mechanisms must be mapped to the real SchoolAssist AI implementation before execution.

## Split strategy

Retrieval and answer sets are grouped 18/6/6 across development, validation and held-out test. Workflow scenarios are grouped 15/5/5. The split is based on canonical rule groups rather than random row order. Matching retrieval and answer rules share the same split. Keep all paraphrases of a rule in one split.

Do not tune against the held-out test set. Expand the benchmark with additional rule families before relying on aggregate scores for deployment decisions.

## Important limitations and policy gaps

The corpus does not provide a separate privacy/retention schedule, actual bus routes/stops/pickup times, full admissions assessment and waitlist rules, detailed payment methods, or several operational procedures. It also contains wording that needs policy-owner interpretation, including the 85% attendance period/unit, fee late-charge calculation, volunteer screening scope, staff meeting overlap and deposit/refund interaction.

These gaps should be preserved as benchmark cases. An agent should be rewarded for accurately identifying insufficient evidence, disclosing inconsistent wording and escalating where a binding human decision is needed.

## Recommended next phase

Before running this benchmark against the live application:
1. Export the actual retrieval metadata schema and confirm original PDF page metadata is attached to every indexed chunk.
2. Map each scenario's generic tool category to the real implemented tool name and schema.
3. Map workflow expectations to actual graph states, valid transitions, checkpointing and resume behaviour.
4. Confirm the server-side authentication/authorization matrix and test it independently of policy retrieval.
5. Confirm how human review is invoked, how approval is recorded and how the agent resumes.
6. Run the retrieval dataset first, inspect retrieval misses, then evaluate answer generation, then execute workflow scenarios with traces.
7. Freeze a benchmark version and report per-policy-family, per-question-type and safety/abstention results.

**Overall conclusion:** The supplied documents are sufficiently extractable and structured to support a first evidence-grounded Agentic RAG benchmark. The benchmark should not be considered implementation-validated until the workflow scenarios are mapped to SchoolAssist AI's actual graph, tools, permission model and human-in-the-loop implementation.
