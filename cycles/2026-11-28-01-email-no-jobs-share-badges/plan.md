# Plan: Email: no-jobs help, share links, README badges

Finalized 2026-11-28, round 1. This file is the plan: build from it. The cycle's intent.md (and spec.md) say why. The user's words are quoted exactly. The same plan as data is `plan.json` next to this file: if anything here is unclear, check it there.

**Goal:** Make every SnapplAI run end in a useful email — matches you can share, or concrete next steps when nothing matched — and show the project's live status in the README.

**Task:** Integrate features 1-3 from the SnapplAI todo: dynamic README badges, 'No job? useful links', share button for postings. Features 4-7 are out.

## Intents

1. **Zero jobs never crashes the run** (`intent-no-crash`): I want the pipeline to finish and send an email even when there is **nothing** to show: LinkedIn returns 0 jobs, the remote/hybrid filter removes everything, the city filter removes everything, or no job reaches `score_config`.
   Check: unit, `pytest tests/test_ai_analyze.py tests/test_ai_summarize.py tests/test_smtp.py -v`; expected: New empty-case tests pass: no UnboundLocalError/KeyError, send_email is called with the no-jobs content
   User: asked "When **0 jobs** are scraped, should the email still be sent (recommended: yes, so you know the run worked), or skipped silently?": "no beacuse is repsonse to next one, you ge tthe 6 link of userful tipes for improve your job research"
2. **No-jobs email tells me what to do next** (`intent-no-jobs-help`): I want the no-jobs email to say **why** it is empty (counts, my current filters) and give me useful links: the same search on LinkedIn and tips to widen my settings — built from my real config values, not guessed.
   Check: unit, `pytest tests/test_smtp.py -k no_jobs -v`; expected: The HTML part contains the LinkedIn search URL with my search_term/location and the current hours_old / score_config values
   User: asked "Any **specific external link** you want in the 'useful links' list (e.g. a job-search-tips article you like)? If not, I use: same search on LinkedIn (last 7 days) + README tuning section.": "you can use 4-6 link that are perfect for in improve generale job research on linkedi nand other"
3. **I can share a job from the email** (`intent-share`): I want each job card in the email to have share links (LinkedIn, WhatsApp, email) that open with the job's title, company and apply link already filled in.
   Check: unit, `pytest tests/test_smtp.py -k share -v`; expected: Each card has wa.me, linkedin share-offsite and mailto links with the URL-encoded apply link
4. **README shows live project status** (`intent-badges`): I want the README to show badges that update by themselves: CI status, latest release, last commit, stars.
   Check: manual, `Open README.md preview on GitHub (or VS Code) after push`; expected: All new badges render (no 'invalid'/'not found'), CI badge shows passing on main
   User: not as written; "we dont do that"

## Boundaries

- **Only features 1-3**: In scope: `main.py`, `src/ai_agents.py`, `src/smtp.py`, `README.md`, `tests/`. Out of scope: setup guide for non-tech users, dedup, trend dashboard, mailing list. **No new dependencies.** Not committed — left for your review.

## Decisions

### How the share links look in each card (`dec-share-style`)

Text links row vs pill buttons vs single forward link
Recommended: **A** — plain text links read well in every mail client (Gmail, Outlook, mobile) and add only one line per card. Emails can't run JavaScript, so a 'button' is always a styled link.
- Options: A. Text links row; B. Pill buttons; C. Single 'Forward' link
- User: "B but share different is thw argument : linkedin whatapp and email"

### What the no-jobs block contains (`dec-nojobs-content`)

**Picked: A. Personalized tips.**
Personalized tips with real settings vs generic links
Recommended: **A** — uses the real values from `file_config.env` (search_term, location, hours_old, score_config, city, work_from_home) and the run counts, so the advice is concrete. A prebuilt LinkedIn search URL repeats your search by hand over the last 7 days.
- Options: A. Personalized tips; B. Generic links
- User: "but i wanna linked on article and video 4 link and 2 video for improve job research"

### Which badges (`dec-badges`)

Status badges next to the existing static ones
Recommended: **Status set** — CI workflow status (`ci.yml`), latest release, last commit, GitHub stars. All from shields.io/GitHub, zero code. A 'jobs found last run' badge needs stored run history (that's the excluded dedup/trend work), so it's not offered.
- Options: Status set (CI, release, last commit, stars); Status set + open issues + repo size; Only CI + release
- User: "no wer dont do that"

### Where the work lands (`dec-git`)

On branch `claude` from `dev`, uncommitted
I create/rebase branch `claude` from `dev` and leave the changes **uncommitted** for your review (your global rule). Commit/PR only when you say so.
- User: "no do in dev directly"

## Found while exploring

- **Today, zero jobs = crash**: In `agentic_analyze`, when no job got a `score` column, `job_all` and `count_id` are never assigned → `UnboundLocalError` at `return`. If the scrape returns 0 rows, `agentic_summarize` fails on `jobs["summary"]` (`KeyError`) before that. The 'No matching jobs' string in `send_email` is therefore never reached. The no-jobs email only makes sense after these guards — they are part of this plan. (src/ai_agents.py:172-195, src/ai_agents.py:50)
- **Score filter can produce an empty email**: When jobs exist but none reaches `score_config`, `jobs_score` becomes `[]`; `send_email` treats it as a list and sends an email with **no cards and no message**. The no-jobs block must trigger on an empty list too, not only on the string. (src/ai_agents.py:188-192, src/smtp.py:44-49)
- **Repo is TDK-99/SnapplAI**: The local remote still points to `AI-Linkedin-job-apply` (GitHub redirects), but the real slug is `TDK-99/SnapplAI`, latest release `v1.9.0`. Badges will use the real slug. (gh repo view)

## Final checks

| Expected | Intent | Method | Command |
|---|---|---|---|
| All pass, including new empty-case tests | intent-no-crash | unit | pytest tests/test_ai_analyze.py tests/test_ai_summarize.py tests/test_smtp.py -v |
| HTML contains counts, real config values and the LinkedIn search URL | intent-no-jobs-help | unit | pytest tests/test_smtp.py -k no_jobs -v |
| Every card has the 3 encoded share links | intent-share | unit | pytest tests/test_smtp.py -k share -v |
| Badges render with live values | intent-badges | manual | README preview |
| Whole suite green (LLM tests need LLM_GEMINI; mocked ones run offline) | intent-no-crash | suite | pytest |
