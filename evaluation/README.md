# SchoolAssist AI Evaluation

## Purpose

This directory contains the source materials, benchmark datasets,
dataset splits and evaluation reports for SchoolAssist AI.

## Source documents

- documents/source_documents/: Individual original policy PDFs.
- documents/merged/: Merged policy PDF.
- documents/extracted_text/: Extracted policy text.
- documents/manifest.json: Source document metadata.

## Benchmark datasets

- datasets/retrieval/: Retrieval ground-truth examples.
- datasets/answers/: Answer-quality reference examples.
- datasets/agentic/: Agentic workflow scenarios.
- datasets/application/: Application and security scenarios.

## Dataset splits

- splits/train.json
- splits/validation.json
- splits/test.json

Keep related questions about the same policy rule in the same split
to reduce data leakage.

## Reports

Evaluation reports should record the dataset version, application
version, model, embedding model, retrieval configuration and date.

## Ground-truth requirements

Every policy answer must be checked against the actual source document.
Record the document ID, original PDF page number, section and supporting
evidence. Do not invent policy rules or evidence.

Agentic scenarios must match the actual implemented workflow and
available tools. Application security scenarios must test real API
permissions and ownership boundaries.

Do not include real student personal information in benchmark data.