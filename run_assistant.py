"""
Runs the eBay support assistant on every test question and saves the answers.

What it does:
  1. Builds the assistant's instructions: prompts/<version>.txt + handoff rules + all help articles.
  2. Reads the test questions from a CSV exported from the "Questions" tab.
  3. Sends each question as its own separate request (a fresh conversation every time).
  4. Saves each answer to results/<version>_answers.csv as soon as it arrives.

Usage (Windows PowerShell, from the project folder):
  python run_assistant.py --dry-run       # builds everything, calls nothing, no key needed
  python run_assistant.py --limit 1       # ask just one question, to check the key and model work
  python run_assistant.py                 # the real run (needs GEMINI_API_KEY set)

The API key is never written in this file. It is read from the GEMINI_API_KEY
environment variable, so this script is safe to put on GitHub.
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# ---- Settings you might change -------------------------------------------
MODEL = "gemini-3.5-flash-lite"  # free tier on Aaron's project (confirmed in AI Studio, 2 Dec 2026)
VERSION = "assistant_v1"       # which instructions file in prompts/ to use (v2 later)
PAUSE_SECONDS = 15             # free tier: 15 RPM, 250K TPM, 500 RPD; ~27K tokens/question -> 15 s is safe
MAX_TRIES = 3                  # retries per question if a request fails

ARTICLES_DIR = Path("docs")                    # the 16 eBay article .txt files
HANDOFF_FILE = Path("notes/handoff-rules.md")
QUESTIONS_FILE = Path("tests/questions.csv")   # exported from the Questions tab
HOLDOUT_FILE = Path("tests/holdout.csv")       # 10 new questions written before v2 (week 2)
RESULTS_DIR = Path("results")
# ---------------------------------------------------------------------------


def build_instructions(version):
    """Put the role, the handoff rules and every article into one block of text."""
    role = (Path("prompts") / f"{version}.txt").read_text(encoding="utf-8").strip()
    handoff = HANDOFF_FILE.read_text(encoding="utf-8").strip()

    article_files = sorted(ARTICLES_DIR.glob("*.txt"))
    if not article_files:
        sys.exit(f"No .txt articles found in {ARTICLES_DIR}/")

    parts = [role, "HANDOFF RULES", handoff, "HELP ARTICLES"]
    for number, path in enumerate(article_files, start=1):
        parts.append(f"===== ARTICLE {number} =====\n" + path.read_text(encoding="utf-8").strip())
    return "\n\n".join(parts), len(article_files)


def read_questions(questions_file):
    """Read the exported sheet. The export has the counter rows on top, so find the row starting with 'ID'."""
    with open(questions_file, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    header_index = next((i for i, row in enumerate(rows) if row and row[0].strip() == "ID"), None)
    if header_index is None:
        sys.exit(f"Couldn't find the header row (starting with 'ID') in {questions_file}")

    header = [h.strip() for h in rows[header_index]]
    id_col, type_col = header.index("ID"), header.index("Type")
    question_col = next(i for i, h in enumerate(header) if h.startswith("Question"))

    questions = []
    for row in rows[header_index + 1:]:
        if len(row) > question_col and row[question_col].strip():
            questions.append({"id": row[id_col].strip(), "type": row[type_col].strip(),
                              "question": row[question_col].strip()})
    return questions


def already_answered(results_file):
    """IDs answered in an earlier run, so a crash or a pause can be resumed without repeats."""
    if not results_file.exists():
        return set()
    with open(results_file, newline="", encoding="utf-8") as f:
        return {row["ID"] for row in csv.DictReader(f) if row.get("Answer")}


def ask_gemini(client, instructions, question):
    """Send one question as a brand-new conversation and return the answer text."""
    if hasattr(client, "interactions"):            # the current Gemini library
        reply = client.interactions.create(model=MODEL, system_instruction=instructions, input=question)
        return reply.output_text
    from google.genai import types                 # fallback for an older library version
    reply = client.models.generate_content(
        model=MODEL, contents=question,
        config=types.GenerateContentConfig(system_instruction=instructions))
    return reply.text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="check everything without calling the API")
    parser.add_argument("--limit", type=int, help="only ask this many questions (e.g. 1 for a first test)")
    parser.add_argument("--version", default=VERSION, help="instructions file in prompts/, e.g. assistant_v2")
    parser.add_argument("--holdout", action="store_true", help="use tests/holdout.csv instead of the main 50")
    args = parser.parse_args()

    version = args.version
    questions_file = HOLDOUT_FILE if args.holdout else QUESTIONS_FILE
    instructions, article_count = build_instructions(version)
    questions = read_questions(questions_file)
    suffix = "_holdout" if args.holdout else ""
    results_file = RESULTS_DIR / f"{version}{suffix}_answers.csv"
    done = already_answered(results_file)
    to_ask = [q for q in questions if q["id"] not in done]
    if args.limit:
        to_ask = to_ask[:args.limit]

    print(f"Instructions: {version}, {article_count} articles, {len(instructions):,} characters")
    print(f"Questions: {len(questions)} found, {len(done)} already answered, {len(to_ask)} to ask")
    print(f"Model: {MODEL}   Results file: {results_file}")

    if args.dry_run:
        print("\nDry run: first question would be ->", to_ask[0]["question"] if to_ask else "(none left)")
        return

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        sys.exit("GEMINI_API_KEY isn't set. See the setup steps in the README.")

    from google import genai
    client = genai.Client(api_key=api_key)

    RESULTS_DIR.mkdir(exist_ok=True)
    new_file = not results_file.exists()
    with open(results_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["ID", "Type", "Question", "Answer", "Model", "Version", "Timestamp", "Error"])

        for n, q in enumerate(to_ask, start=1):
            answer, error = "", ""
            for attempt in range(1, MAX_TRIES + 1):
                try:
                    answer = ask_gemini(client, instructions, q["question"])
                    error = ""
                    break
                except Exception as e:                      # rate limit, network blip, etc.
                    error = f"{type(e).__name__}: {e}"
                    # 400/401/403 = bad key, bad model name or bad request: retrying won't help, so stop.
                    if any(c in error for c in ("Error code: 400", "Error code: 401", "Error code: 403",
                                                "400 INVALID", "401 UNAUTH", "403 PERMISSION")):
                        print(f"\n  #{q['id']} failed and retrying won't fix it. Full error:\n  {error[:1000]}")
                        print("\nStopped. Nothing was saved for this question. Fix the cause, then run again.")
                        return
                    wait = PAUSE_SECONDS * attempt * 2
                    print(f"  #{q['id']} attempt {attempt} failed ({error[:300]}); waiting {wait}s")
                    time.sleep(wait)

            writer.writerow([q["id"], q["type"], q["question"], answer, MODEL, version,
                             datetime.now().isoformat(timespec="seconds"), error])
            f.flush()                                       # saved now, even if the next one crashes
            print(f"[{n}/{len(to_ask)}] #{q['id']} {'ok' if answer else 'FAILED'}")
            time.sleep(PAUSE_SECONDS)

    print(f"\nDone. Answers saved to {results_file}")


if __name__ == "__main__":
    main()
