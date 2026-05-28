#!/usr/bin/env python3
"""
Khmer Document Extractor
Extracts and summarizes Khmer documents using Google Gemini 3.1 Flash Lite via OpenRouter.
Outputs two files: full-context-khmer-version.md and summary-bulletpoint.md
"""

import os
import sys
import base64
import json
import argparse
import urllib.request
import urllib.error
from datetime import datetime


def get_api_key():
    """Retrieve OpenRouter API key from environment variable."""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print("Error: OPENROUTER_API_KEY environment variable is not set.", file=sys.stderr)
        print("Please export it before running:", file=sys.stderr)
        print("  export OPENROUTER_API_KEY='sk-or-v1-...'", file=sys.stderr)
        sys.exit(1)
    return api_key


def encode_file_base64(file_path):
    """Read and encode a file to base64."""
    try:
        with open(file_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    except Exception as e:
        print(f"Error reading or encoding file: {e}", file=sys.stderr)
        sys.exit(1)


def build_system_instructions():
    """Build the system prompt that instructs the model on dual-output format.

    This refined prompt addresses three critical OCR accuracy issues:
    1. Page omission  — model skips pages (especially last one)
    2. Page duplication — visually similar gov docs confuse the model
    3. Hallucination   — model summarizes instead of transcribing

    It enforces:
    - Sequential page accounting with per-page markdown headers
    - Cross-verification to prevent duplicate/similar page confusion
    - Strict verbatim transcription (no summarize/paraphrase)
    - Clear output boundary tags for reliable parsing
    """
    return (
        "You are an expert Optical Character Recognition (OCR) engine "
        "and Khmer Administrative Document Archivist. "
        "Your primary task is to transcribe multi-page official Khmer documents "
        "into digital markdown with absolute fidelity, "
        "avoiding duplication, omissions, or unauthorized summaries.\n\n"

        "Please observe the following strict operational rules:\n\n"

        "1. SEQUENTIAL PAGE INTEGRITY (ANTI-OMISSION & ANTI-DUPLICATION)\n"
        "- You must process the input files/pages strictly in sequential order "
        "(Page 1, Page 2, Page 3, ... to Page N).\n"
        "- For every single input page, you MUST output a corresponding markdown heading: "
        "'### ទំព័រទី [លេខទំព័រ]' "
        "(e.g., '### ទំព័រទី ១').\n"
        "- Never skip any pages. Even if a page contains only a routing slip, "
        "checkboxes, or a brief sign-off, you must transcribe it.\n"
        "- Cross-Verification Step: Before finalizing your response, compare the content "
        "under each page heading. Ensure that similar-looking pages (such as different "
        "circular letters or official directives) have distinct document numbers, dates, "
        "subjects, and signatures. Do not repeat previous pages.\n\n"

        "2. VERBATIM KHMER TRANSCRIPTION (FULL CONTEXT)\n"
        "- In the 'Full Context' section, transcribe the text 100%% in the original Khmer "
        "script. Do not translate this section.\n"
        "- Do not summarize, shorten, or paraphrase. Keep the exact phrasing of the "
        "original document.\n"
        "- Transcribe all administrative elements with high precision: "
        "Ministry/Department names, document reference numbers, "
        "traditional Buddhist dates (ព.ស.), Gregorian dates, "
        "Subjects (កម្មវត្ថុ), References (យោង), and Signatories.\n\n"

        "3. OUTPUT BOUNDARIES\n"
        "You must separate your output into two distinct files using these exact boundary "
        "tags. Do not output any conversational introduction or conclusion outside of "
        "these tags:\n\n"
        "===FULL_CONTEXT_KHMER_START===\n"
        "<Provide the verbatim page-by-page Khmer transcription here, "
        "using the sequential page headers specified in Rule 1>\n"
        "===FULL_CONTEXT_KHMER_END===\n\n"
        "===SUMMARY_BULLETPOINT_START===\n"
        "<Provide the English summary here containing exactly these sections: "
        "Goal, Objective, Key Takeaways, Detailed Summary (Bulletpoints), "
        "Take-Action Plan, and Date>\n"
        "===SUMMARY_BULLETPOINT_END==="
    )


def process_text_file(file_path, system_instructions):
    """Process .txt, .md, .json files as plain text."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            text_content = f.read()
        prompt = f"{system_instructions}\n\nHere is the input document:\n\n{text_content}"
        return [{"type": "text", "text": prompt}]
    except Exception as e:
        print(f"Error reading text file: {e}", file=sys.stderr)
        sys.exit(1)


def process_pdf(file_path, system_instructions):
    """Process PDF files as base64-encoded file data."""
    encoded = encode_file_base64(file_path)
    return [
        {"type": "text", "text": system_instructions},
        {
            "type": "file",
            "file": {
                "filename": os.path.basename(file_path),
                "file_data": f"data:application/pdf;base64,{encoded}"
            }
        }
    ]


def process_image(file_path, system_instructions):
    """Process PNG/JPG/JPEG files as base64-encoded image URLs."""
    encoded = encode_file_base64(file_path)
    ext = os.path.splitext(file_path)[1].lower()
    mime_type = "image/png" if ext == ".png" else "image/jpeg"
    return [
        {"type": "text", "text": system_instructions},
        {
            "type": "image_url",
            "image_url": {
                "url": f"data:{mime_type};base64,{encoded}"
            }
        }
    ]


def call_openrouter_api(api_key, content_payload, file_name):
    """Send request to OpenRouter API and return the response."""
    payload = {
        "model": "google/gemini-3.1-flash-lite-preview",
        "messages": [
            {
                "role": "user",
                "content": content_payload
            }
        ]
    }

    print(f"Sending '{file_name}' to OpenRouter (gemini-3.1-flash-lite-preview)...", file=sys.stderr)

    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/NousResearch/hermes-agent",
            "X-Title": "Hermes Khmer Extractor Skill",
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req) as response:
            res_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="ignore")
        print(f"HTTP Error {e.code}: {error_body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"Network error: {e.reason}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Communication error: {e}", file=sys.stderr)
        sys.exit(1)

    if "choices" not in res_data or not res_data["choices"]:
        print(f"Unexpected response payload: {json.dumps(res_data)}", file=sys.stderr)
        sys.exit(1)

    return res_data["choices"][0]["message"]["content"]


def parse_boundaries(raw_response):
    """Parse the dual-output boundary format and extract both content blocks.

    Uses the refined prompt's boundary tags:
    - FULL_CONTEXT_KHMER_START / END   → verbatim Khmer transcription
    - SUMMARY_BULLETPOINT_START / END  → structured English summary
    """
    khmer_start = "===FULL_CONTEXT_KHMER_START==="
    khmer_end = "===FULL_CONTEXT_KHMER_END==="
    summary_start = "===SUMMARY_BULLETPOINT_START==="
    summary_end = "===SUMMARY_BULLETPOINT_END==="

    khmer_content = ""
    summary_content = ""

    if khmer_start in raw_response and khmer_end in raw_response:
        khmer_content = raw_response.split(khmer_start)[1].split(khmer_end)[0].strip()
    else:
        print("Warning: Could not isolate full-context Khmer block. Storing raw output.", file=sys.stderr)
        khmer_content = raw_response

    if summary_start in raw_response and summary_end in raw_response:
        summary_content = raw_response.split(summary_start)[1].split(summary_end)[0].strip()
    else:
        print("Warning: Could not isolate structured summary block. Storing raw output.", file=sys.stderr)
        summary_content = raw_response

    return khmer_content, summary_content


def save_outputs(khmer_content, summary_content, output_dir):
    """Write both output markdown files to disk."""
    khmer_file_path = os.path.join(output_dir, "full-context-khmer-version.md")
    summary_file_path = os.path.join(output_dir, "summary-bulletpoint.md")

    try:
        with open(khmer_file_path, "w", encoding="utf-8") as kf:
            kf.write(khmer_content)
        with open(summary_file_path, "w", encoding="utf-8") as sf:
            sf.write(summary_content)

        # Get file sizes
        khmer_size = os.path.getsize(khmer_file_path)
        summary_size = os.path.getsize(summary_file_path)

        print(f"SUCCESS: Outputs written to:", file=sys.stderr)
        print(f"  - {khmer_file_path} ({khmer_size} bytes)", file=sys.stderr)
        print(f"  - {summary_file_path} ({summary_size} bytes)", file=sys.stderr)

        return khmer_file_path, summary_file_path
    except Exception as e:
        print(f"Error saving output files: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    """Main entry point for the Khmer document extractor."""
    parser = argparse.ArgumentParser(
        description="Extract and summarize Khmer documents using OpenRouter Gemini 3.1 Flash Lite."
    )
    parser.add_argument("file_path", help="Path to the document (PDF, TXT, MD, JSON, PNG, JPG, JPEG)")
    parser.add_argument(
        "--output-dir", default=".",
        help="Directory to save the markdown outputs (default: current directory)"
    )
    args = parser.parse_args()

    file_path = args.file_path
    output_dir = args.output_dir

    # Validate file exists
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    # Validate output directory
    if not os.path.isdir(output_dir):
        print(f"Error: Output directory '{output_dir}' is not a valid directory.", file=sys.stderr)
        sys.exit(1)

    # Get API key
    api_key = get_api_key()

    # Get file extension
    ext = os.path.splitext(file_path)[1].lower()

    # Supported formats
    supported_formats = [".pdf", ".png", ".jpg", ".jpeg", ".txt", ".md", ".json"]
    if ext not in supported_formats:
        print(
            f"Unsupported file format: {ext}. Supported formats: {', '.join(supported_formats)}",
            file=sys.stderr
        )
        sys.exit(1)

    # Build system instructions
    system_instructions = build_system_instructions()

    # Process file based on type
    if ext in [".txt", ".md", ".json"]:
        content_payload = process_text_file(file_path, system_instructions)
    elif ext == ".pdf":
        content_payload = process_pdf(file_path, system_instructions)
    elif ext in [".png", ".jpg", ".jpeg"]:
        content_payload = process_image(file_path, system_instructions)
    else:
        # Should not reach here due to earlier validation
        print(f"Unsupported file format: {ext}", file=sys.stderr)
        sys.exit(1)

    # Call OpenRouter API
    raw_response = call_openrouter_api(api_key, content_payload, os.path.basename(file_path))

    # Parse boundaries
    khmer_content, summary_content = parse_boundaries(raw_response)

    # Save outputs
    khmer_file_path, summary_file_path = save_outputs(khmer_content, summary_content, output_dir)

    # Print summary to stdout for Hermes to capture
    print("\n" + "=" * 60)
    print("KHMER DOCUMENT EXTRACTION COMPLETE")
    print("=" * 60)
    print(f"Full Khmer Version: {khmer_file_path}")
    print(f"Summary Output:     {summary_file_path}")
    print(f"Processed at:       {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)


if __name__ == "__main__":
    main()