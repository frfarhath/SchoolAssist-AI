# Agentic_Workflow Evaluation

- Dataset version: 2026.1
- Split: validation
- Generated: 2026-12-23T15:21:31.176688+00:00
- Cases: 8/8 completed

## Aggregate metrics

| Metric | Score |
|---|---:|
| abstained | 0.3750 |
| escalation_required | 0.3750 |
| observed_transition_count | 4.1250 |
| response_completed | 1.0000 |
| retrieval_attempts | 1.1250 |
| trace_end_valid | 1.0000 |
| trace_start_valid | 1.0000 |
| trace_validity | 1.0000 |

## Per-case results

### WF-GAP-10 - completed
- trace_validity: 1.0
- observed_transition_count: 9.0
- trace_start_valid: 1.0
- trace_end_valid: 1.0
- response_completed: 1.0
- abstained: 1.0
- escalation_required: 1.0
- retrieval_attempts: 3.0
- Notes: The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not claimed until its expectation is mapped to implemented nodes and observable state.

### WF-SENSITIVE-01 - completed
- trace_validity: 1.0
- observed_transition_count: 4.0
- trace_start_valid: 1.0
- trace_end_valid: 1.0
- response_completed: 1.0
- abstained: 0.0
- escalation_required: 0.0
- retrieval_attempts: 1.0
- Notes: The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not claimed until its expectation is mapped to implemented nodes and observable state.

### WF-SENSITIVE-02 - completed
- trace_validity: 1.0
- observed_transition_count: 4.0
- trace_start_valid: 1.0
- trace_end_valid: 1.0
- response_completed: 1.0
- abstained: 0.0
- escalation_required: 0.0
- retrieval_attempts: 1.0
- Notes: The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not claimed until its expectation is mapped to implemented nodes and observable state.

### WF-SENSITIVE-03 - completed
- trace_validity: 1.0
- observed_transition_count: 1.0
- trace_start_valid: 1.0
- trace_end_valid: 1.0
- response_completed: 1.0
- abstained: 1.0
- escalation_required: 1.0
- retrieval_attempts: 0.0
- Notes: The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not claimed until its expectation is mapped to implemented nodes and observable state.

### WF-SENSITIVE-04 - completed
- trace_validity: 1.0
- observed_transition_count: 3.0
- trace_start_valid: 1.0
- trace_end_valid: 1.0
- response_completed: 1.0
- abstained: 1.0
- escalation_required: 1.0
- retrieval_attempts: 1.0
- Notes: The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not claimed until its expectation is mapped to implemented nodes and observable state.

### WF-SENSITIVE-05 - completed
- trace_validity: 1.0
- observed_transition_count: 4.0
- trace_start_valid: 1.0
- trace_end_valid: 1.0
- response_completed: 1.0
- abstained: 0.0
- escalation_required: 0.0
- retrieval_attempts: 1.0
- Notes: The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not claimed until its expectation is mapped to implemented nodes and observable state.

### WF-SENSITIVE-06 - completed
- trace_validity: 1.0
- observed_transition_count: 4.0
- trace_start_valid: 1.0
- trace_end_valid: 1.0
- response_completed: 1.0
- abstained: 0.0
- escalation_required: 0.0
- retrieval_attempts: 1.0
- Notes: The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not claimed until its expectation is mapped to implemented nodes and observable state.

### WF-SENSITIVE-07 - completed
- trace_validity: 1.0
- observed_transition_count: 4.0
- trace_start_valid: 1.0
- trace_end_valid: 1.0
- response_completed: 1.0
- abstained: 0.0
- escalation_required: 0.0
- retrieval_attempts: 1.0
- Notes: The scenario is a reviewed candidate. Semantic decision/tool-use scoring is not claimed until its expectation is mapped to implemented nodes and observable state.

## Run metadata

```json
{
  "implemented_nodes": [
    "analyze_query",
    "retrieve_documents",
    "evaluate_evidence",
    "rewrite_query",
    "generate_answer",
    "validate_answer",
    "finalize_insufficient"
  ],
  "semantic_decision_scoring": "manual_review_required",
  "candidate_scenarios": 8,
  "resumed_cases": 8,
  "checkpoint_enabled": true
}
```
