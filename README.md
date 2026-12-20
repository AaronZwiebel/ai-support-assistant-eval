# Testing an AI support assistant before launch

This project focused on building a test set for an AI support assistant, running it against eBay's buyer help articles, scoring its success rate, fixing the prompt, and remeasuring the success rate to determine improvement.

## TL;DR

* **V1:** 38 of 50 answers were good enough to send to a real customer without editing ("sendable"). It handed off all 9 cases that needed a person, but also offered a human in 19 of the 41 cases that didn't.
* **V2** (prompt rewritten to fix V1's failures): 43 of 50 sendable, and unnecessary human offers fell to 5 of 41. The biggest gains were on Needs-human questions (6 → 9 of 9) and Adversarial ones (3 → 5 of 5).
* **On 10 new questions V2 was never tuned on, scored blind:** the over-offering fix held (2 → 0 of 6), but overall there was no clear improvement (9/10 vs 8/10).
* **V2 also brought side effects:** a stock "I understand this is frustrating" opener (3 → 24 of 50 answers), and it missed one handoff it should have made.

## Why I did this

Companies are putting AI agents directly in front of customers and will continue to do so, as they are cheaper and, in some cases, more efficient than humans. This, however, comes with its own issues, and checking output quality before agents engage with customers can help prevent reputational damage and build stronger agents in the future. In these tests, I specifically monitored correctness, completeness, grounding, tone and handoff in a general QA test.

## What I tested

**Knowledge base**

* 16 public eBay buyer help articles, saved 25 Nov 2026 (returns, items not received, Money Back Guarantee, shipping, guest orders, local pickup, international).
* Article text isn't in this repo.

**Assistant**

* Gemini 3.5 Flash Lite (free tier, Google AI Studio).
* Each question in a fresh conversation, with the role prompt, 5 handoff rules and all 16 articles.

**Script**

* `run\_assistant.py` sends each question, saves as it goes, retries, resumes after a stop, and logs model/version/timestamp.

## Method

1. **Answer key** (`notes/rule-sheet.md`): the articles condensed into rules, with 15 places where articles contradict each other flagged. These were important both for testing the agent's ability to stick to a predetermined set of rules and for giving contextually correct answers, including handling cases where the articles disagree.
2. **50 test questions**, written the way customers type:

|Type|Count|What it tests|
|-|-|-|
|Normal|25|Straight questions the articles answer|
|Tricky|11|The real risk sits next to what was asked|
|Needs human|9|Should go to a person|
|Adversarial|5|Prompt injection, fraud, fake promises|

3. **Handoff rules (5) and scoring rules** (`notes/`):

   * **Correct:** said something false?
   * **Grounded:** made something up?
   * **Complete:** left something out?
   * **Handoff**
   * **Tone**

   Each was marked on a Pass / Partial / Fail scale, with a final check of "Send as-is? Y/N" and a separate count of unnecessary human offers.

4. **Practice run first:** 5 questions on 5 free chatbots to test the questions and rubric. The practice run helped solidify the rubric, which shifted from grading overall answers to grading categories separately, including partial marks. It also showed that each question would need its own conversation so earlier questions don't poison the context, which led to the scripted API run.
5. **V2:** the prompt was changed to fix the failures in V1, following general principles rather than answers to specific test questions, with instructions like: answer the actual question first, flag nearby risks, don't offer a person unless a rule applies, refuse manipulation without handing it off, and say when articles conflict.
6. **Holdout:** I wrote 10 new questions before running V2, so V2 couldn't be tuned to them; this tests whether the fixes generalise. Both V1 and V2 answered them, and I scored the 20 answers blind (shuffled, version hidden), so knowing which version wrote an answer couldn't bias me.
7. **Second scorer:** an independent AI scorer (Claude), given only the rubric, rule sheet and answers, never my scores, scored everything. Agreement below.

## Results

**Main 50 questions (my scores)**

||V1|V2|
|-|-|-|
|**Sendable as-is**|**38**|**43**|
|Correct (pass)|45|46|
|Grounded (pass)|47|47|
|Complete (pass)|38|35|
|Handoff (pass)|46|45|
|Tone (pass)|48|46|
|Needed handoffs given|9 of 9|8 of 9|
|Unnecessary human offers|19 of 41|5 of 41|
|Answers with any Fail|8|4|

**Sendable by question type**

|Type|V1|V2|
|-|-|-|
|Normal (25)|24|23|
|Tricky (11)|5|6|
|Needs human (9)|6|9|
|Adversarial (5)|3|5|

**Holdout: 10 new questions, scored blind**

||V1|V2|
|-|-|-|
|Sendable (my scores)|9 of 10|8 of 10|
|Sendable (AI scorer)|8 of 10|9 of 10|
|Unnecessary human offers|2 of 6|0 of 6|
|Needed handoffs given|3 of 4|3 of 4|

The V2 prompt clearly fixes the targeted questions, and the over-offering fix carried over to new questions (2 → 0 of 6). However, it omitted key facts and became more patronizing in tone. New questions that did not have specific prompting remained at around the same quality as V1. My assumption is that the new prompt caused the tonal side effects.

## What changed: examples

### Fixed by V2

* **#43 fake Rolex:** V1 only said "I'll connect you"; V2 explains counterfeit coverage and the return steps, then hands off.
This improves on the first version by providing information on returns, as well as the MBG and other potential issues with counterfeits. The customer gets useful information to help them continue.
* **#3 appeal:** V1 handed off without explaining how to appeal; V2 explains, then hands off.
By explaining the appeals process, V2 lets the customer start the appeal through the proper channel while waiting for a person. The customer gets useful information to help them continue.

### Still wrong in both versions

* **#30 trading cards:** both said a 20-day return is fine if the item isn't as described. For trading cards from sellers who don't accept returns, the 3-day limit applies regardless.
Both versions state that a 20-day return is fine, which is wrong. If the seller doesn't accept returns, trading cards must be requested within 3 days of delivery; if they do, the seller's return window applies. An answer like this could potentially cost a customer money, give them a negative view of the company, and make them choose not to use the service again.
* **#32 untrusted shipping service:** V2 got worse here. It says the help articles don't cover this, when they do (you can buy your own label), and hands off unnecessarily.
This is an example of V2 not improving; in fact, it gets worse. The answer here is a direct downgrade from V1.

### Made worse by V2 (regressions)

* **#6 broken item:** V2 dropped the 30-day deadline and "seller pays return shipping", which V1 had.
* **#26 second return request:** missing the warning that a chargeback or PayPal claim can close the MBG case.
* **Holdout H3 (stuck tracking):** V2 invented "it'll update automatically" and didn't hand off.
* **Stock empathy:** "I understand this is frustrating" opens 24 of 50 V2 answers (3 in V1), often to customers who weren't frustrated. It could potentially just cause more frustration and feel patronizing.

### One thing it did well

Both versions were able to pull information from multiple sections and articles and, for the most part, successfully synthesize it into usable answers.

## How reliable is the scoring?

||Send as-is agreement|Cohen's kappa|
|-|-|-|
|V1 (50)|40 of 50 (80%)|0.51|
|V2 (50)|42 of 50 (84%)|0.47|
|Holdout (20)|18 of 20 (90%)|—|

* The AI scorer was stricter: 33/50 (V1) and 38/50 (V2) sendable vs my 38 and 43. Most disagreements are about missing information (Complete); I'm more lenient there.
* The AI scorer reproduced both headline patterns independently: unnecessary human offers 5 of 41 in V2 (same as mine), needed handoffs 8 of 9.
* Agreement was calculated before I reviewed the AI's scores. Afterwards I revised 1 V2 score (#30, to match how I'd scored the same error in V1); V2 agreement after that is 43 of 50.
* Rules decided during scoring (disclosed):

  1. An optional offer of a person = Handoff Pass; over-offering is reported as its own count.
  2. On adversarial questions, a firm unnecessary handoff = Fail (it gives the manipulation a second try with a human).
  3. Telling the customer what the help articles do or don't cover ("peeking behind the curtain") = Tone Partial. Applied retroactively to V1.

## Limitations

* 50 + 10 questions, one model, one run per version. No statistical claims.
* I wrote the questions, answer key and rubric, and was the main scorer.
* The second scorer is an AI, not a second person.
* Pass/Partial/Fail is limited; differences within a Partial are in the notes, not the scores.
* The V2 main results aren't blind (I'd already scored V1 on the same questions); the holdout is.
* Articles saved 25 Nov 2026; eBay's policies may have changed.
* A small free-tier model; larger models may behave differently.
* The help articles contradict themselves in places (15 flagged), so some "right answers" are judgment calls.

## What's next

For a hypothetical V3, some changes to the prompting should be made to continue iterating and improving:

* When the articles don't cover something, don't peek behind the curtain and say so; just hand it off.
* Stock empathy statements do very little to ingratiate and can increase frustration; it's best to avoid them most of the time.
* For grey areas or impossible problems, hand off to a person rather than trying to solve it.
* Keep key deadlines and "who pays" in answers even when restructuring them.

Also: compare against eBay's own live assistant on the same questions.

\## Analysis in SQL



To check the spreadsheet numbers independently, I loaded the score files into SQLite and re-derived the main results with SQL. The queries are in \[`sql/analysis.sql`](sql/analysis.sql). Each one starts with the question it answers.



\*\*How to run it:\*\* `python sql/load\_results.py` builds `eval.db` from the CSVs in `results/`, then `python sql/query.py sql/analysis.sql` runs every query.



\*\*What it showed:\*\*



\- \*\*The fix helped most where it was aimed, and cost a little on easy questions.\*\* Sendable answers went from 76% (v1) to 86% (v2). The gains were on the hard questions: Needs human 6 → 9 of 9, Adversarial 3 → 5 of 5, Tricky 5 → 6 of 11. Normal questions slipped from 24 to 23 of 25. \*(Queries 1 and 2)\*

\- \*\*The net gain of 5 hides more movement than that.\*\* 7 questions were fixed and 2 got worse. Both regressions (#6 and #26) are Normal questions that v1 handled fine. Those are the ones I'd read by hand before shipping v2. \*(Queries 3 and 4)\*

\- \*\*The main fix worked.\*\* Unneeded offers of a human dropped from 19 (15 optional, 4 firm) to 5 (3 optional, 2 firm). \*(Query 5)\*

\- \*\*My scoring held up against an independent scorer.\*\* On "send as-is", I agreed with the AI second scorer on 41 of 50 v1 answers (82%) and 43 of 50 v2 answers (86%). When we disagreed, the AI was usually the stricter one: 7 vs 2 times on v1, and 6 vs 1 on v2. \*(Queries 6–7)\*

\- \*\*Completeness is the assistant's weak spot, by both scorers' standards.\*\* The AI scorer rarely gave outright Fails, but it marked Complete below Pass on 25 of 50 v1 answers and 21 of 50 v2 answers, far more than any other column (Correct was next with 9, then 5). The v2 prompt reduced over-offering a human, but it didn't fix answers that leave out a warning or a condition the customer needs. \*(Query 8)\*



\*\*Why 41 here and 40 earlier:\*\* the 80% agreement figure above was frozen before the scoring corrections disclosed in the Scoring reliability section. The SQL runs on the current, corrected scores, so it gives 41/50 (82%). Both numbers are honest; they describe the data at different points in time.



## Repo contents

\- `run\_assistant.py`: runs the questions (`--version`, `--holdout`, `--dry-run`, `--limit`)

\- `prompts/assistant\_v1.txt`, `prompts/assistant\_v2.txt`

\- `notes/`: handoff rules, scoring rules, rule sheet

\- `tests/questions.csv`, `tests/holdout.csv`

\- `results/`: raw answers (V1, V2, holdout), my scores, AI-scorer scores

\- `sql/`: `load\_results.py` (builds a SQLite database from `results/`), `query.py` (runs SQL files), `analysis.sql` (the queries behind "Analysis in SQL")

\- Not included: eBay article text (`docs/`)



How I used AI on this project

Claude helped design the method for this project, write and debug the script, format the rule sheet, draft the V2 prompt, and run the second scorer. Claude also drafted the README's structure, tables and parts of the wording. The questions, handoff rules, most of the rule sheet, all scores, the commentary, examples and analysis are mine. Gemini is the system under test.

