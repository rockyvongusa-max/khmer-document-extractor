---
name: khmer-document-extractor
description: Extracts, translates, and processes Khmer documents (PDFs, text files, or images) using Google Gemini 3.1 Flash Lite via OpenRouter. Outputs full-context-khmer-version.md and summary-bulletpoint.md.
version: 1.0.0
author: Assistant
license: MIT
compatibility: Python 3.x, OpenRouter API Key
---

# Khmer Document Extractor

This skill coordinates the ingestion of Khmer script documents (such as scanned PDFs, images, or raw text files) and utilizes Gemini 3.1 Flash Lite Preview to transcribe and summarize the information.

## When to Use

Use this skill when:

- The user provides or points to a document containing Khmer script.
- The user requests a transcription, full-text extraction, or English/Khmer summary of a Khmer document.
- The user explicitly asks for the generation of `full-context-khmer-version.md` or `summary-bulletpoint.md`.

## Prerequisites

- An OpenRouter API key configured in the environment: `OPENROUTER_API_KEY`.
- Python 3.x with basic file access. The bundled Python script relies entirely on standard libraries, so no additional pip installations are required.

## Procedure

1. Locate the local file specified by the user. Supported formats are `.pdf`, `.png`, `.jpg`, `.jpeg`, `.txt`, and `.md`.
2. Identify or prompt for the desired output directory (defaulting to the current working directory).
3. Run the helper script to execute the remote API call and perform parsing:
   ```bash
   python3 ~/.hermes/skills/khmer-document-extractor/scripts/extract_khmer.py <path_to_document> [--output-dir <output_directory>]
   ```
4. Wait for the API call to complete. The script handles Base64 formatting of the document payload and standard boundary parsing of the dual-format model response.
5. Verify that both requested markdown files have been generated:
   - `full-context-khmer-version.md`
   - `summary-bulletpoint.md`
6. Present the summary elements to the user in chat once the process finishes.

## Output Specifications

### 1. `full-context-khmer-version.md`

This file must contain the complete text extracted or translated from the source document, keeping the original Khmer script and structure as accurate to the original source as possible.

### 2. `summary-bulletpoint.md`

This file must present a structured digest in English containing exactly the following sections:

- **Goal**: High-level intent/purpose.
- **Objective**: Specific target points.
- **Key Takeaways**: Primary insights and overarching messages.
- **Detailed Summary (Bulletpoints)**: Detailed contextual summary.
- **Take-Action Plan**: Concrete, step-by-step next steps.
- **Date**: Any relevant document dates extracted (or current date if omitted in the source).

## Refined Prompt Architecture (v2.0)

The extraction script uses a refined 3-rule system prompt that addresses three critical OCR accuracy issues commonly observed with multi-page Khmer government documents:

1. **Sequential Page Integrity** — Enforces per-page markdown headers (`### ទំព័រទី ១`, `### ទំព័រទី ២`, etc.) and a mandatory cross-verification step to prevent page omission or duplication of visually similar consecutive pages.

2. **Verbatim Khmer Transcription** — The full-context section must be 100% Khmer script, never translated, never summarized, never paraphrased. All administrative elements (document numbers, Buddhist dates ព.ស., Gregorian dates, signatories) must be transcribed exactly.

3. **Output Boundaries** — Two strict boundary tags separate the two outputs, enabling reliable parsing:
   - `===FULL_CONTEXT_KHMER_START===` / `===FULL_CONTEXT_KHMER_END===`
   - `===SUMMARY_BULLETPOINT_START===` / `===SUMMARY_BULLETPOINT_END===`

## Pitfalls & Troubleshooting

- **API Errors**: If the script exits with an HTTP or authorization error, verify the `OPENROUTER_API_KEY` environment variable is set and valid.
- **Page Omission or Duplication**: If the output shows fewer pages than expected, or duplicate pages, this indicates the model lost track of sequential page order. The refined system prompt now enforces per-page markdown headers (`### ទំព័រទី ១`) and cross-verification to prevent this. Re-run the extraction if pages are missing.
- **Hallucination/Summarization**: If the Khmer output reads as a summary rather than verbatim text, the model may have deviated from the transcription instructions. The prompt now explicitly forbids summarization inside the full-context section.
- **Complex Scans**: Hand-written Khmer documents can suffer from reduced OCR accuracy. If the model output appears fragmented, report this limitation to the user and suggest high-contrast digital scans.
- **File Not Found**: Ensure the provided file path is correct and accessible.
- **Token Limits**: Large documents may exceed model context limits — suggest splitting large PDFs into smaller sections if needed.

## Verification

- Confirm that both `full-context-khmer-version.md` and `summary-bulletpoint.md` are present in the designated directory and are non-empty.
- Report file paths and sizes to the user after successful generation.