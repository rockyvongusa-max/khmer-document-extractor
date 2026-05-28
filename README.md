# Khmer Document Extractor

A Hermes Agent custom skill for extracting, transcribing, and summarizing Khmer script documents (PDFs, images, text files) using **Google Gemini 3.1 Flash Lite** via OpenRouter.

## What it does

1. **Full Khmer Transcription** — Verbatim page-by-page extraction in original Khmer script, with per-page headers (`### ទំព័រទី ១`, etc.)
2. **English Summary** — Structured digest with: Goal, Objective, Key Takeaways, Detailed Summary, Take-Action Plan, and Date

## Outputs

| File | Contents |
|------|----------|
| `full-context-khmer-version.md` | Complete verbatim Khmer transcription |
| `summary-bulletpoint.md` | Structured English summary |

## Usage

```bash
export OPENROUTER_API_KEY='sk-or-v1-...'

python3 scripts/extract_khmer.py /path/to/document.pdf --output-dir ./output
```

## Supported Formats

`.pdf` `.png` `.jpg` `.jpeg` `.txt` `.md` `.json`

## Prompt Architecture (v2.0)

The extraction uses a refined 3-rule system prompt addressing common Khmer OCR failure modes:

1. **Sequential Page Integrity** — Per-page markdown headers + cross-verification step to prevent page omission or duplication
2. **Verbatim Khmer Transcription** — 100% Khmer script in full-context section, no summarize/paraphrase
3. **Output Boundaries** — Strict `===FULL_CONTEXT_KHMER_START/END===` and `===SUMMARY_BULLETPOINT_START/END===` tags

## Requirements

- Python 3.x (stdlib only — no pip dependencies)
- OpenRouter API key (`OPENROUTER_API_KEY` env var)

## Hermes Agent Installation

```bash
# Copy to your Hermes skills directory
cp -r khmer-document-extractor ~/.hermes/skills/

# Or install inside a project
mkdir -p ./skills && cp -r khmer-document-extractor ./skills/
```

Then tell Hermes: *"Extract the Khmer PDF at ./my-document.pdf using the khmer-document-extractor skill."*

## License

MIT