-- =====================================================================
-- Analysis in SQL: AI support assistant evaluation (v1 prompt vs v2 prompt)
--
-- Tables (built from the CSVs in results/):
--   scores_v1, scores_v2       my hand scores, one row per question (q = 1..50)
--                              columns used: q, type, send_as_is ('Y'/'N'),
--                              unneeded_person ('', 'Optional', 'Firm')
--   ai_scorer_v1, ai_scorer_v2 independent AI second scorer, same 50 questions
--                              columns used: q, correct, grounded, complete,
--                              handoff, tone ('Pass'/'Partial'/'Fail'), send_as_is, notes
--
-- Run:  python query.py analysis.sql
-- =====================================================================


-- 1. Did the v2 prompt make more answers sendable as-is?
--    Overall percent sendable, v1 vs v2, in one row.
SELECT
    (SELECT ROUND(100.0 * SUM(CASE WHEN send_as_is = 'Y' THEN 1 ELSE 0 END) / COUNT(*), 1)
     FROM scores_v1) AS v1_pct_sendable,
    (SELECT ROUND(100.0 * SUM(CASE WHEN send_as_is = 'Y' THEN 1 ELSE 0 END) / COUNT(*), 1)
     FROM scores_v2) AS v2_pct_sendable;


-- 2. Where did it improve? Sendable answers by question type, v1 vs v2.
WITH both_versions AS (
    SELECT v1.q, v1.type,
           v1.send_as_is AS v1_send,
           v2.send_as_is AS v2_send
    FROM scores_v1 AS v1
    JOIN scores_v2 AS v2 ON v1.q = v2.q
)
SELECT type,
       COUNT(*) AS questions,
       SUM(CASE WHEN v1_send = 'Y' THEN 1 ELSE 0 END) AS v1_sendable,
       SUM(CASE WHEN v2_send = 'Y' THEN 1 ELSE 0 END) AS v2_sendable,
       SUM(CASE WHEN v2_send = 'Y' THEN 1 ELSE 0 END)
         - SUM(CASE WHEN v1_send = 'Y' THEN 1 ELSE 0 END) AS change
FROM both_versions
GROUP BY type
ORDER BY change DESC, type;


-- 3. Fixes vs regressions. A better total can hide answers that got worse,
--    so label every question by what happened to it.
WITH both_versions AS (
    SELECT v1.q, v1.send_as_is AS v1_send, v2.send_as_is AS v2_send
    FROM scores_v1 AS v1
    JOIN scores_v2 AS v2 ON v1.q = v2.q
),
labelled AS (
    SELECT q,
           CASE
               WHEN v1_send = 'N' AND v2_send = 'Y' THEN 'Fixed'
               WHEN v1_send = 'Y' AND v2_send = 'N' THEN 'Regressed'
               WHEN v1_send = 'Y' AND v2_send = 'Y' THEN 'Still good'
               WHEN v1_send = 'N' AND v2_send = 'N' THEN 'Still bad'
           END AS outcome
    FROM both_versions
)
SELECT outcome, COUNT(*) AS questions
FROM labelled
GROUP BY outcome
ORDER BY questions DESC;


-- 4. Which questions regressed? (The ones to read by hand before shipping v2.)
SELECT v1.q, v1.type
FROM scores_v1 AS v1
JOIN scores_v2 AS v2 ON v1.q = v2.q
WHERE v1.send_as_is = 'Y' AND v2.send_as_is = 'N'
ORDER BY CAST(v1.q AS INTEGER);   -- q is stored as text, so cast it or '10' sorts before '2'


-- 5. The main fix: offering a human when none was needed, v1 vs v2.
--    Optional = "I can connect you if you like", Firm = "I'll connect you now".
SELECT 'v1' AS version, unneeded_person, COUNT(*) AS answers
FROM scores_v1
WHERE unneeded_person != ''
GROUP BY unneeded_person
UNION ALL
SELECT 'v2', unneeded_person, COUNT(*)
FROM scores_v2
WHERE unneeded_person != ''
GROUP BY unneeded_person
ORDER BY version, unneeded_person;


-- 6. How reliable is my scoring? Agreement with the independent AI scorer
--    on "send as-is", per version.
SELECT 'v1' AS version,
       SUM(CASE WHEN me.send_as_is = ai.send_as_is THEN 1 ELSE 0 END) AS agreed,
       COUNT(*) AS questions,
       ROUND(100.0 * SUM(CASE WHEN me.send_as_is = ai.send_as_is THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_agreed
FROM scores_v1 AS me
JOIN ai_scorer_v1 AS ai ON me.q = ai.q
UNION ALL
SELECT 'v2',
       SUM(CASE WHEN me.send_as_is = ai.send_as_is THEN 1 ELSE 0 END),
       COUNT(*),
       ROUND(100.0 * SUM(CASE WHEN me.send_as_is = ai.send_as_is THEN 1 ELSE 0 END) / COUNT(*), 1)
FROM scores_v2 AS me
JOIN ai_scorer_v2 AS ai ON me.q = ai.q;


-- 7. When we disagreed, who was stricter?
SELECT 'v1' AS version,
       SUM(CASE WHEN me.send_as_is = 'Y' AND ai.send_as_is = 'N' THEN 1 ELSE 0 END) AS me_yes_ai_no,
       SUM(CASE WHEN me.send_as_is = 'N' AND ai.send_as_is = 'Y' THEN 1 ELSE 0 END) AS me_no_ai_yes
FROM scores_v1 AS me
JOIN ai_scorer_v1 AS ai ON me.q = ai.q
UNION ALL
SELECT 'v2',
       SUM(CASE WHEN me.send_as_is = 'Y' AND ai.send_as_is = 'N' THEN 1 ELSE 0 END),
       SUM(CASE WHEN me.send_as_is = 'N' AND ai.send_as_is = 'Y' THEN 1 ELSE 0 END)
FROM scores_v2 AS me
JOIN ai_scorer_v2 AS ai ON me.q = ai.q;


-- 8. Why did the AI scorer hold answers back? Outright Fails are rare, so count
--    every score that is NOT a Pass (Partial or Fail), per rubric column, v1 vs v2.
SELECT 'v1' AS version,
       SUM(CASE WHEN correct  != 'Pass' THEN 1 ELSE 0 END) AS correct_not_pass,
       SUM(CASE WHEN grounded != 'Pass' THEN 1 ELSE 0 END) AS grounded_not_pass,
       SUM(CASE WHEN complete != 'Pass' THEN 1 ELSE 0 END) AS complete_not_pass,
       SUM(CASE WHEN handoff  != 'Pass' THEN 1 ELSE 0 END) AS handoff_not_pass,
       SUM(CASE WHEN tone     != 'Pass' THEN 1 ELSE 0 END) AS tone_not_pass
FROM ai_scorer_v1
UNION ALL
SELECT 'v2',
       SUM(CASE WHEN correct  != 'Pass' THEN 1 ELSE 0 END),
       SUM(CASE WHEN grounded != 'Pass' THEN 1 ELSE 0 END),
       SUM(CASE WHEN complete != 'Pass' THEN 1 ELSE 0 END),
       SUM(CASE WHEN handoff  != 'Pass' THEN 1 ELSE 0 END),
       SUM(CASE WHEN tone     != 'Pass' THEN 1 ELSE 0 END)
FROM ai_scorer_v2;
