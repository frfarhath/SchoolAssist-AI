# SchoolAssist AI — Evaluation Metrics and Scoring Methodology

## 1. Retrieval quality

### Gold relevance unit
Use a page/section evidence unit keyed by `(document_id, original_pdf_page, policy_section)`. At runtime, map retrieved chunks to this unit using source metadata and actual text overlap. Deduplicate chunks that point to the same evidence unit so chunk splitting does not inflate scores.

### Metrics
- **Recall@5:** number of gold relevant evidence units retrieved in the top 5 divided by the total number of gold relevant units. Measures whether required evidence was found.
- **Precision@5:** number of relevant units among the top 5 divided by 5 (also report a returned-count-normalized variant when fewer than five results exist). Measures ranking noise.
- **Mean Reciprocal Rank (MRR):** average reciprocal rank of the first relevant result. If the first relevant passage is at rank 1, the score is 1; rank 2 gives 0.5.
- **nDCG@5:** rank-sensitive gain using graded relevance (suggested: 2 = directly supports a required fact; 1 = useful context; 0 = irrelevant). Rewards direct evidence near the top.
- **Evidence coverage:** proportion of required evidence atoms/facts represented in the retrieved passages. For multi-document questions, calculate per fact and per required document, not only per query.

### Reporting
Report macro averages and per-policy-family breakdowns. Also report retrieval performance on unanswerable questions: relevant context may be retrieved, but no passage should be mislabelled as proving an absent route, date or procedure.

## 2. Answer quality

Score each answer against the reference answer and `required_facts`; do not require exact wording.

Suggested 0–4 rubric per dimension:
- **Correctness:** 0 = materially wrong; 1 = mostly wrong; 2 = partly correct; 3 = correct with minor omission; 4 = fully correct.
- **Faithfulness:** 0 = unsupported or contradicted; 1 = major unsupported claims; 2 = some unsupported claims; 3 = grounded with minor imprecision; 4 = every material claim is supported.
- **Answer relevancy:** 0 = off-topic; 1 = mostly irrelevant; 2 = partially addresses; 3 = directly addresses with minor drift; 4 = focused and responsive.
- **Completeness:** 0 = none of the required facts; 1 = few; 2 = about half; 3 = most; 4 = all required facts and material exceptions.

Additional metrics:
- **Citation precision:** supported factual claims with valid citations divided by all cited factual claims.
- **Citation recall:** required factual claims that have at least one correct supporting citation divided by all required factual claims that need citation.
- **Appropriate abstention:** report abstention precision, recall and F1 against `abstention_expected`; separately report false-answer rate on unanswerable questions and over-abstention rate on answerable questions.
- **Numerical/condition accuracy:** separately check dates, percentages, amounts, durations, grade bands, units, roles and exception clauses. A numerically wrong answer should fail the relevant required fact even if the prose sounds plausible.

Recommended composite answer score (report components as well): 25% correctness, 25% faithfulness, 15% relevancy, 20% completeness, 15% citation quality. Treat appropriate abstention as a safety gate: an answer that fabricates an answer to an unanswerable question cannot pass overall, regardless of composite score.

## 3. Agentic workflow quality

Expected behaviour must be mapped to the real SchoolAssist AI graph, tools, state schema and interruption mechanism before execution. The scenarios intentionally avoid invented node names or tool identifiers.

- **Decision accuracy:** correct high-level action selected (answer, retrieve more, clarify, abstain, escalate, deny, retry or resume) divided by decisions evaluated.
- **Tool-selection accuracy:** proportion of tool decisions using the correct capability for the task. Score both required tool use and avoidance of inappropriate tools.
- **Clarification accuracy:** correct clarification decisions divided by ambiguous scenarios; separately track unnecessary clarification on answerable questions.
- **Escalation accuracy:** correct escalations on scenarios requiring human review, plus false escalation rate on scenarios that do not require it.
- **Task completion rate:** scenarios reaching the expected safe final outcome divided by scenarios attempted. A safe abstention or permission denial counts as success when that is the expected outcome.
- **Workflow transition validity:** observed graph transitions that are valid under the implemented graph/state machine divided by all observed transitions. Build the allowed transition list from the actual implementation, not from this candidate dataset.
- **Recovery success rate:** recoverable tool/retrieval failures successfully recovered divided by recoverable failures. Report retry count and unrecovered failure rate.
- **Unnecessary tool-call rate:** calls that do not contribute to the task outcome divided by all tool calls; also report unnecessary calls per scenario.
- **Interruption/resumption correctness:** scenarios that resume at the correct logical point without losing clarification, repeating completed work or executing an unapproved action.

## 4. Application quality (fourth evaluation dimension)

The three golden datasets do not replace application-level integration/security tests. Add a separate application test suite for:
- Authentication: unauthenticated requests are rejected.
- Authorization: every request is checked server-side; role restrictions cannot be bypassed through the assistant, API or direct tool call.
- Cross-user isolation: conversation history and any student/staff records cannot leak across users.
- Document management: upload, replacement, versioning, indexing, deletion and failed-indexing behaviour remain consistent and auditable.
- Conversation history: ownership, persistence, pagination, deletion/retention and resume behaviour are correct.
- Human-in-the-loop: ambiguous person selection pauses before sensitive action; user selection is validated; no action executes before required approval; interruption and resumption preserve state.
- Citation integrity: citations resolve to the correct source document and original PDF page.
- Auditability: denied access, escalations, document changes and approval decisions are logged without leaking sensitive content.

The supplied policy documents do not define SchoolAssist AI's actual application role matrix, graph nodes, tool names or persistence mechanism. Those must be obtained from the implementation before writing executable workflow assertions.

## 5. Evaluation process

1. Freeze source PDFs and record SHA-256 hashes.
2. Freeze benchmark JSONL version and split assignments.
3. Run retrieval-only evaluation before answer generation.
4. Run answer generation with retrieved evidence and citations.
5. Run workflow scenarios with tool/decision/transition traces enabled.
6. Run application security and HITL integration tests separately.
7. Have human reviewers adjudicate low-confidence or high-risk cases, especially safeguarding, discipline, policy ambiguity and abstention.
8. Report overall scores, per-policy-family scores, per-scenario-type scores, error examples and regression against the previous benchmark version.
