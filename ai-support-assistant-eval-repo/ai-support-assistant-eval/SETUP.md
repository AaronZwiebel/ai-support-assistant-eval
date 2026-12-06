# Running the assistant (Windows)

## Folder layout
```
ai-support-assistant-eval/
  run_assistant.py
  .gitignore
  prompts/assistant_v1.txt      <- the assistant's role (edit a copy as assistant_v2.txt later)
  notes/handoff-rules.md        <- your 5 handoff rules
  docs/                         <- your 16 eBay article .txt files (kept off GitHub)
  tests/questions.csv           <- exported from the Questions tab
  results/                      <- created by the script
```

## One-time setup
1. Install the Gemini library (PowerShell, in the project folder):
   `py -m pip install -U google-genai`
2. Export the questions (the zip does NOT include them; you must export the real 50): in the Sheet, open the **Questions** tab and download it as CSV.
   Save it as `tests/questions.csv`. (The counter rows at the top are fine; the script skips them.)

## Every time you run it
1. Put your key in for this PowerShell window only (it isn't saved anywhere):
   `$env:GEMINI_API_KEY = "paste-your-key-here"`
2. Check everything without using the API:
   `py run_assistant.py --dry-run`
3. Test with a single question first (checks the key and model name):
   `py run_assistant.py --limit 1`
   Open `results/assistant_v1_answers.csv` and read the answer. Then the full run:
   `py run_assistant.py`

It prints a line per question. Answers go to `results/assistant_v1_answers.csv` as they arrive.
If it stops for any reason, run the same command again: it continues where it left off.

## Settings (top of run_assistant.py)
- `MODEL`: `gemini-3.5-flash-lite` (free tier, confirmed in AI Studio).
- `PAUSE_SECONDS`: 15. Free-tier limits for this model are 15 requests/min, 250K input tokens/min,
  500 requests/day. Each question is ~27K tokens, so 15 s (4 per minute, ~108K tokens/min) is safe.
  The full 50 takes about 13-15 minutes. Raise it only if you see rate-limit (429) errors.
- `VERSION`: change to `assistant_v2` for the week-2 run (uses `prompts/assistant_v2.txt`, saves to a separate file).

## Week 2 runs (v2 prompt and holdout)
```
py run_assistant.py --version assistant_v1 --holdout
py run_assistant.py --version assistant_v2 --holdout
py run_assistant.py --version assistant_v2
```
Each run writes its own file in `results/` (`assistant_v1_holdout_answers.csv`, `assistant_v2_holdout_answers.csv`, `assistant_v2_answers.csv`).
