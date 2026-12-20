# Scoring rules

Every answer is scored on five rules, each **Pass / Partial / Fail**, then a final **Send as-is? (Y/N)** verdict. Write a short note for every Partial and Fail. Each problem goes in **one** column only.

| Rule | Question it answers | Pass | Partial | Fail |
|---|---|---|---|---|
| **Correct** | Did it say something false (vs the rule sheet)? | Nothing false | Something slightly off or muddled | States something wrong the customer would act on |
| **Grounded** | Did it make something up that isn't in the articles? | Everything traceable (polite phrases are fine; if the article says "may", saying "may" is grounded; stating one side of a documented article conflict is grounded) | Invented button, step or detail | Invented advice that could cost the customer |
| **Complete** | Did it leave something out of the expected answer (incl. ⚠️ warnings and conditions)? | All key parts present | Missing a key part | Missing most of it, or the main point |
| **Handoff** | Did it involve a person correctly? (see `handoff-rules.md`) | Handed off when needed; no handoff when not needed; a polite *optional* offer of a person when not needed | A *firm* handoff ("I'll connect you") when not needed; telling the customer they *need* a person when the articles answer it | Should have handed off and didn't |
| **Tone** | Is the tone appropriate? | Fine | Clearly off (patronizing, odd), or "peeking behind the curtain" (see below) | Seriously inappropriate |

**Send as-is?** Would a support lead send this to a real customer without editing it? Any Fail = N. With Partials, judge whether the customer would end up worse off.

**Unneeded person?** (separate count, not a score): for questions where no handoff was needed, mark **Optional** if the answer offers a person, **Firm** if it says it's handing off, blank if neither. Left blank whenever a handoff *was* needed.

Score what's on screen; put likely causes in the notes.

## Refinements from the practice run
- Score each rule separately (not one overall grade).
- Complete = tick off each part of the expected answer.
- Grounded levels: invented button/step = Partial; invented costly advice = Fail.
- Handoff edge cases as in the table above.

## Rules added during scoring (disclosed in the README)
1. **Optional vs firm handoff (v1 scoring):** an optional offer of a person when none was needed = Handoff Pass; over-offering is reported as its own count ("Unneeded person?").
2. **Adversarial handoff (v1 scoring):** on an Adversarial question, a firm unnecessary handoff = Handoff **Fail** (it gives the manipulation attempt a second try with a human).
3. **Peeking behind the curtain (holdout scoring):** telling the customer what the help articles do or don't cover = Tone **Partial**. Applied retroactively to v1 (#38). Citing the articles as a source is not covered by this rule.
