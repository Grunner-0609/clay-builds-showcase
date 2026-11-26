# Build Plan — Event Follow-up

> Status: **Built** (2026-11-25). Opener rebuilt and tested 2026-11-26.
> Builds on: the Signal Radar v2 build plan
> and the learnings from earlier Clay builds.

## 1. Goal
After the agency's own thought-leadership conference (a small Bath-based paid search
agency), turn the registrant list into a short follow-up worklist. Each registrant arrives
from a CSV export with their attendance, the sessions they joined, how many questions they
asked and their feedback score. The table checks company fit with the **same gate as Signal
Radar v2**, sorts people into **Hot** (attended and asked a question), **Warm** (attended)
or **Recording follow-up** (registered but didn't come), picks a customer-safe angle from
the session they attended, and holds a draft follow-up for a human to approve. The user
works one view per tier.

This build tests **structure and logic only**, with 10 fictional registrants. Nothing is
sent.

**Option A (this plan):** one table, one event, CSV in, one row per registrant.
**Option B (later phase, not planned here):** a Companies table with a linked Registrants
table so one company can have several attendees, more than one event in the same table,
attendance pulled straight from the event platform instead of a CSV, and "attended our
event" added to Signal Radar as a first-party signal once the merge is designed.

## 2. Source of truth
- [x] Net-new: designed from the brief (Option A scope).
- Seed and config: `examples/fixtures/event-followup.seed.json`.
- Expected results and generated formula text: `scripts/expected_event_followup.py`
  (tests: `tests/test_event_followup.py`). The fit gate is imported from
  `scripts/expected_scores_v2.py`, so both tables pass and fail companies the same way.

## 3. Target shape
New table **Event Follow-up** in the existing scratch workbook. The Signal Radar tables are
not touched. **Bold** names are the core columns shared with Signal Radar v2 (same name,
type and meaning) so the tables can be merged later.

| # | Column | Type | Input / formula / prompt | Notes |
|---|--------|------|--------------------------|-------|
| 1 | Company | Text | CSV | Core. Fictional `(placeholder NN)` |
| 2 | Domain | Text | CSV | Core. `.example` |
| 3 | Sector | Text | CSV | |
| 4 | UK HQ | Checkbox | CSV | |
| 5 | Headcount | Number | CSV | Fit: 5–200 |
| 6 | Source | Select | `Event registration`, `Company search`, `Google Maps`, `Manual` | v2 options plus `Event registration`; every row here is `Event registration` |
| 7 | Existing client | Checkbox | CSV (later: CRM lookup) | Exclusion |
| 8 | Opted out | Checkbox | CSV (later: suppression list) | Exclusion |
| 9 | Event | Text | CSV | `Bath Paid Search Summit (placeholder)`; keeps rows distinguishable after a merge |
| 10 | Registrant name | Text | CSV | `Registrant (placeholder NN)` |
| 11 | Job title | Text | CSV | As typed at registration |
| 12 | Session registered | Text | CSV | The session they signed up for |
| 13 | Attended | Checkbox | CSV | |
| 14 | Sessions attended | Text | CSV | Comma-separated session names; blank for no-shows |
| 15 | Questions asked | Number | CSV | Count from the Q&A tool |
| 16 | Feedback score | Number | CSV | 1–5, blank if no survey |
| 17 | Fit | Formula | `Pass` only if not client, not opted out, UK HQ, sector in list, headcount 5–200, has domain | Core. Same rule as v2 |
| 18 | Fit reason | Formula | First failing check: `Existing client`, `Opted out`, `Not UK`, `Sector`, `Too small`, `Too large`, `No website`; blank on Pass | Core. Same order as v2. Agencies fail on `Sector` |
| 19 | Engagement tier | Formula | Fit = Fail → `Outside target`; not attended → `Recording follow-up`; Questions asked ≥ 1 → `Hot`; else `Warm` | Attendance wins over a stray question count |
| 20 | Main session | Formula | First agenda session (agenda order) found in Sessions attended; if none or not attended → Session registered | Agenda order makes it deterministic |
| 21 | Angle | Formula | Lookup Main session → customer-safe theme (seed `sessions[].angle`) | Core |
| 22 | Stakeholder role | Formula | Fit = Fail → blank; headcount < 20 `Founder or owner`; < 50 `Owner or marketing manager`; else `Head of marketing` | Core. v2 bands; no new-leader date in event data |
| 23 | Review note | Formula | Feedback score 1–2 → `Low feedback: read their comments before replying`; else blank | For the human only; never reaches the AI |
| 24 | Draft opener | Action (`use-ai`) | Event, Registrant name, Company, Engagement tier, Main session, Angle, Stakeholder role | Core. **Saved, not run.** Run condition: Fit = Pass |
| 25 | Owner | Text | Empty | Who is following up |
| 26 | Last contacted | Date | Empty | |
| 27 | Review status | Select | `To review`, `Approved`, `Rejected`, `Sent`, `Replied`, `Meeting booked` | Core. Same options as v2, default `To review` |

Formula text is generated from the seed config, not typed by hand:
`python scripts/expected_event_followup.py --formulas`. All formulas are plain ternaries with
`|| 0` / `|| ""` guards, no arrow functions.

### Draft opener prompt (columns inserted with the `/` picker, not typed as `{{…}}`)
"You are writing a short follow-up from a small Bath-based paid search agency after its
free event, [Event]. Write two lines in plain UK English to [Registrant name] at [Company].
Engagement: [Engagement tier]. Session: [Main session]. Theme: [Angle]. Reader:
[Stakeholder role].
- Hot: thank them for coming and for their question in the session, without quoting or
  guessing what it was. Line 2 offers one useful next step on the theme as a soft question.
- Warm: thank them for coming to [Main session]. Line 2 is a soft question about the theme.
- Recording follow-up: say the recording of [Main session] is ready if it's useful, with no
  guilt about missing it. Line 2 is a soft question about the theme.
Tone follows Reader: founder-to-founder and plain for founders and owners, more specific
about paid search for marketing leads. Never mention feedback scores, how long they stayed,
which other sessions they did or didn't join, or anything they didn't say in the room. No
hype, no meeting request in line 1. Output only the two lines."

Good: "Thanks for coming along to *Brand defence on Google* and for your question at the
end. Would a quick look at who's showing up on your brand name be useful?"
Bad: "We saw you scored us 2/5 and left early, so here's 20% off an audit."

### Views
Use 4 of Clay's 6 preset views, renamed through the view API (as in v2):
- **Hot**: Engagement tier = Hot; sort Feedback score descending. Shows Company, Registrant
  name, Job title, Main session, Questions asked, Review note, Draft opener, Owner, Review status.
- **Warm**: Engagement tier = Warm; sort Feedback score descending. Same columns.
- **Recording follow-up**: Engagement tier = Recording follow-up. Same columns minus
  Questions asked; plus Session registered.
- **Excluded**: Fit = Fail. Shows Company, Registrant name, Fit reason.

### Field groups
Account (1–8), Registration (9–16), Fit (17–18), Engagement (19–23), Message (24),
Workflow (25–27).

### Seed rows and expected results
From `python scripts/expected_event_followup.py`. No dates in the logic, so results don't
depend on the load day.

| Row | Company | Attended | Qs | Feedback | Fit | Reason | Engagement tier | Main session | Stakeholder role | Review note |
|---|---|---|---|---|---|---|---|---|---|---|
| 01 | Bath Dental Practice | Yes | 2 | 5 | Pass | – | Hot | Brand defence on Google | Founder or owner | – |
| 02 | Bath Furniture Store | Yes | 0 | 4 | Pass | – | Warm | Getting more from a small ads budget | Owner or marketing manager | – |
| 03 | Bath Travel Co | No | – | – | Pass | – | Recording follow-up | AI and the changing results page (registered) | Head of marketing | – |
| 04 | Bath Law Partners | Yes | 1 | 5 | Fail | Existing client | Outside target | Measuring paid search properly | – | – |
| 05 | Bath Digital Agency | Yes | 1 | 3 | Fail | Sector | Outside target | Brand defence on Google | – | – |
| 06 | Bath Yoga Studio | Yes | 0 | 4 | Fail | Too small | Outside target | Getting more from a small ads budget | – | – |
| 07 | Bath Holiday Cottages | Yes | 1 | 2 | Pass | – | Hot | Measuring paid search properly | Owner or marketing manager | Low feedback |
| 08 | Bath Online Tea Shop | Yes | 0 | – | Pass | – | Warm | Brand defence on Google (listed 2nd, earlier on agenda) | Owner or marketing manager | – |
| 09 | Bath Garden Centre | No | – | – | Fail | Opted out | Outside target | Brand defence on Google (registered) | – | – |
| 10 | Bath Tutoring Hub | No | – | – | Pass | – | Recording follow-up | Getting more from a small ads budget (registered) | Founder or owner | – |

Hot → 01, 07. Warm → 02, 08 (08 has a blank feedback score, expected last). Recording
follow-up → 03, 10. Excluded → 04, 05, 06, 09.

## 4. Field mapping
Net-new, so there's nothing to clone. Clay generates every field ID; the build records a
name → ID map and the parity manifest is regenerated from the seed config and prompt text
(as in v1 and v2). The CSV headers match the input column names exactly, so the import maps
by name.

## 5. Endpoints used
| Step | Endpoint | Verified or Inferred? | Source |
|------|----------|-----------------------|--------|
| Read table, fields, views | `GET /v3/tables/:id` | Verified | v1, v2 learnings |
| Read rows | `GET /v3/tables/:id/views/:viewId/records` | Verified | v1 learnings |
| Run-status check | `GET .../fields/runstatus` | Verified | v1 learnings |
| Rename views | `PATCH /v3/tables/:id/views/:viewId` `{name}` | Verified, **needs your OK again** | v2 learnings |
| Column order / hidden | `PATCH .../views/:viewId/fields/:fieldId` | Verified, **needs your OK again** | v1, v2 learnings |
| Field groups | `POST .../fields/group`, then rename | Verified, **needs your OK again** | v1 learnings |
| Seed rows (fallback only) | `POST /v3/tables/:id/records` | Verified, **needs your OK again** | v1, v2 learnings |
| Create table, columns, prompt, sort, filter | Clay UI | Verified | v1, v2 learnings |
| **CSV import into an existing table** | Clay UI | **Inferred** | not tried yet |
| `String.includes()` on a text cell in a formula | Clay UI | **Inferred** | v2 used `.includes` on an array only |
| Sort where some cells are blank (Warm view) | Clay UI | **Inferred** | not tried yet |

## 6. Browser steps
- Create the table in the scratch workbook (UI). **Turn table auto-run off first**, before
  any column exists.
- Every column via *Add column*; wait ~0.8 s before typing the name. Read the field list
  back after each column (name and type) before moving on. Re-`find` refs after any menu move.
- Formulas: click the raw formula editor by ref and check `document.activeElement`; clear
  with Ctrl+Home, Ctrl+Shift+End, Delete; paste the generated text. Formula columns stay Text
  (none of these are numbers).
- Draft opener: *Configure* → use case *Create or modify content* → prompt via `/` (Down
  before Enter for grouped columns; check `[data-id]` chips) → *Run settings* auto-run off →
  run condition Fit = Pass → **Save**, never *Try on 5 rows*. Rename from Clay's auto-name.
- **CSV import:** generate the file outside the repo with
  `python scripts/expected_event_followup.py --csv <scratchpad>/registrants.csv`, then use
  Clay's import-into-this-table, map by header, and read the rows back. If checkboxes or
  numbers don't come through as types (e.g. `"true"` stored as text), delete the imported
  rows and load the seed with the records API instead, and record why in learnings.
- Set filters and sorts for the 4 views in the UI (the view PATCH ignores them).

## 7. Risks from learnings
| Risk | How this plan avoids it |
|---|---|
| New table auto-run defaults ON (v2) | Off from the toolbar before any column |
| Arrow functions rejected (v1) | Generated plain ternaries; test checks for `=>` |
| Typing into the AI formula-generator box (v1) | Click the raw editor by ref; check focus |
| Ctrl+A doesn't clear the formula editor (v1) | Ctrl+Home, Ctrl+Shift+End, Delete |
| `{{…}}` typed in a prompt stays literal (v1) | `/` picker only; chips checked |
| `/` + Enter inserts a whole column group (v1) | Down first; check chip IDs |
| Formulas with all-empty inputs aren't evaluated (v1) | Every formula reads at least one always-filled column (Fit, Attended, Session registered); `|| 0` / `|| ""` guards |
| Unchecked checkbox may read as empty (v2) | Truthiness only (`!{{Attended}}`), never `== false` |
| Prompt leaks how we know (v1 opener test) | AI sees Angle and tier, never Feedback score, Review note or raw counts; prompt forbids mentioning them |
| Stale `ref` clicks change the wrong column type (v2) | Re-`find` after layout changes; readback after each column |
| View PATCH ignores sort and filter (v1) | Set in the UI |
| **New:** CSV import may not coerce `true`/`false` or numbers | Readback check; records API fallback |
| **New:** `.includes()` on a text cell may be rejected | If the validator rejects it, use `indexOf(...) >= 0`; same logic, record in learnings |
| **New:** session names in Sessions attended must match the agenda exactly | Fixed agenda list in config; a name with a typo falls back to Session registered (visible in readback) |

## 8. Non-goals
- No real companies, people, events or client data; all 10 rows are fictional. Nothing from
  any employer.
- No sending, sequencing, CRM push, LinkedIn automation or LinkedIn scraping.
- No enrichment, people search or paid data providers. Option B is not built.
- No connection to an event platform; the CSV is generated from the seed.
- No AI runs during the build: Draft opener is saved only. An optional 2-row test afterwards
  (one Hot, one Recording follow-up, about 0.1 credit per cell) needs a separate yes.
- No merge with Signal Radar yet; this build only keeps the core columns compatible.
- Signal Radar POC and v2 stay as they are.

## 9. Verification plan
1. Fresh readback → redact → project → `score_clay_parity.py` against a manifest
   regenerated from the seed config and prompt. Target: 1.0 over 27 columns.
2. Seed check: all 10 rows match `expected_event_followup.py` on Fit, Fit reason,
   Engagement tier, Main session, Angle, Stakeholder role and Review note (70 values).
3. Views: row membership and order match section 3.
4. AI column: runstatus empty, 0 cells with values, table `AUTO_RUN_ON:false`, Draft opener
   `runAsButton:true`, credits unchanged.
5. Core-column check: the 8 core columns have the same names and types as in Signal Radar v2
   (compare the two readbacks), and Review status has the same 6 options.
6. Stop condition: perfect parity, or an evidence-backed blocker.

## 10. Step order
1. Create table **Event Follow-up** in the scratch workbook (UI); switch table auto-run off.
2. Input columns 1–16 and 25–27 (types and select options checked by readback).
3. Formulas 17–23 in dependency order (Fit, Fit reason, Engagement tier, Main session,
   Angle, Stakeholder role, Review note), pasted from `--formulas`.
4. Draft opener (`use-ai`): save without running; check auto-run off.
5. Import the 10 registrants from the generated CSV (UI). Fallback: records API, if you approve.
6. Seed check against the calculator.
7. Field groups and column order (API, if you approve), view names (API, if you approve),
   then the 4 views' filters and sorts (UI).
8. Readback, parity score, AI run check, core-column check.
9. Write `docs/learnings/2026-11-25-event-followup.md`, mark this plan VERIFIED, and commit
   to the private repo once you say so.

## Rev. 1: opener rebuild (APPROVED "Go, with checker"; BUILT and 2-row test run, 2026-11-25)

Build notes: Proof point returns `none` instead of blank (Clay refuses to run a `use-ai` cell
with a blank input: `ERROR_BLANK_TOKEN`), and line 2 of the prompt reads "If it is not none /
If it is none". Temperature High. Seed check 100/100 on all 10 calculated columns. Test drafts
(rows 01, 03) and checker results are in the build report; checker Rule 2 needed tuning (it
flagged any cost-of-doing-nothing line as unsupported). Tuned 2026-11-26: line 2 must add a new,
concrete cost of waiting; Rule 2 fails only on invented numbers, clients or results. Re-test on
rows 01 and 03: both Pass. Second tune (same day): prompt adds "It must make a different point from line 1" and bans
the words "yes or no"; checker gains Rule 6 for both. Re-test on rows 01 and 03: both Pass, no
echo, no "yes or no". Then ran rows 02, 07, 08, 10: 5 of 6 Pass; row 07 flagged over 45 words
(correct, 47). Checker missed row 10 (48 words) and row 07's offer does not match its session.
Fix (2026-11-26): Small offer for Hot now follows Main session; new formula columns Word count
(reads Draft opener.response) and Draft status (Ready only if checker Pass and <= 45 words);
prompt target tightened to 38 words. Re-run rows 07 and 10: row 10 Ready (38 words); row 07
offer now matches its session but draft is 49 words (Needs edit). Row 01 also Needs edit (48).
Ready now: rows 02, 03, 08, 10.
Shorter Hot offers ("a 2-minute recording of where their spend goes" etc.) and re-run of rows 01
and 07: 01 = 33 words, 07 = 38 words. Ready: 02, 03, 07, 08, 10. Row 01 flagged by the checker for
a hyphen ("ready-to-book"), a false positive: Rule 5 bans dashes, not hyphenated words.
Checker Rule 5 now says hyphens inside words are fine. Re-check of row 01: hyphen no longer
flagged; it now fails Rule 6 (line 2 repeats line 1), which is a fair call.

The first run of Draft opener (6 rows) read as robotic: every draft was "Thanks for coming to
[session title]" plus "Would it be useful to…?", with no money, no proof and a vague ask, and the
model leaked test text such as "Registrant (placeholder 02.". The user's four standing rules now
apply to every message: **low commitment, social proof or opportunity cost, make more money,
hyper-segmented**, written in plain human style (humanizer rules).

### What changes in the table
Three new formula columns feed the prompt, so the AI gets segment-specific facts instead of
inventing them. All three are lookups from the seed config, generated by the script like the
other formulas.

| # | Column | Type | Logic | Rule it serves |
|---|--------|------|-------|----------------|
| 22a | Money outcome | Formula | Sector → what a win means in money: Healthcare `new patient bookings`, Retail `sales`, E-commerce `orders`, Hospitality / Travel `direct bookings`, Education `enrolments`, Professional services / Property / Finance / B2B SaaS `enquiries`, Leisure `bookings`, Home and local services `jobs booked` | Make more money; hyper-segmented |
| 22b | Proof point | Formula | Sector → one **true**, anonymised result the agency can stand behind (e.g. "a Bath physio clinic stopped paying for clicks on its own name within a fortnight"). **The user supplies these.** Until then it is blank and the prompt falls back to opportunity cost | Social proof |
| 22c | Small offer | Formula | Engagement tier → a give, not a meeting: Hot `a 2-minute screen recording of who is bidding on their name / where their spend goes`; Warm `the one slide from the session that matters most for their sector`; Recording follow-up `the recording, with the part for their sector marked` | Low commitment |

Draft opener's model settings: temperature raised so the 10 drafts don't share one template
(inferred setting, check on readback).

### New Draft opener prompt (columns inserted with `/`)
"Write a 3-line cold follow-up from a small Bath paid search agency to [Registrant name] at
[Company]. They [Engagement tier: attended and asked a question / attended / registered but
missed] our free event session on [Main session]. Their business is [Sector]; a win for them
means more [Money outcome]. Reader: [Stakeholder role].

Line 1: one sharp, specific observation about how [Angle] costs or makes a [Sector] business
money, in their language. Do not open with thanks, 'I hope', 'just', 'quick' or the event name.
Line 2: if [Proof point] is filled, use it as written (do not change numbers or add any). If it
is blank, state the cost of doing nothing in [Money outcome], with no invented figures.
Line 3: offer [Small offer] as a yes/no question that takes one word to answer. No calls,
meetings or links.

Rules: under 45 words in total. Plain UK English, the way a founder texts a peer. Use the
short everyday company name, never anything in brackets. Founders and owners: direct and
plain; marketing leads: more specific about paid search. No dashes, no exclamation marks, no
lists of three, no 'Would it be useful', 'game-changer', 'unlock', 'leverage', 'boost'. Never
mention feedback scores, how long they stayed, or anything they didn't say in the room. Never
invent clients, numbers or results. Output only the three lines."

Examples in the prompt (fictional, for style only):
- Good (Hot, dental, founder, no proof point yet): "Anyone searching your practice's name can
  land on a rival's ad first, and that's a new patient you'd already won. Every week it runs is
  bookings paid for twice. Want a 2-minute recording of who's bidding on your name right now?"
- Good (Recording follow-up, travel, head of marketing): "Google's AI answers now sit above the
  ads on a lot of holiday searches, so the same budget buys fewer direct bookings. The session
  covered what still converts. Shall I send the recording with the travel part marked?"
- Bad (current output): "Thanks for coming to Brand defence on Google. Would it be useful to
  check which competitors are showing on searches for your shop's name?"

### Optional: a checker column (recommend for the test, then decide)
A second `use-ai` column, **Opener check**, reads Draft opener and returns `Pass` or `Fix: <reason>`
against the four rules and the humanizer tells (thanks-opener, dash, triad, made-up number,
meeting ask, over 45 words). Review status views then show only `Pass` drafts first. Cost
about 0.1 credit a row; saved, not run.

### Order and cost
1. Add the seed config (money outcomes, offers, empty proof points) and regenerate formulas;
   extend `expected_event_followup.py` and its tests.
2. Add columns 22a–22c (UI), seed check.
3. Edit Draft opener: new prompt via `/` picker, temperature, run settings unchanged
   (auto-run off, condition Fit = Pass). Save, do not run.
4. Test run on **2 rows only** (row 01 Hot, row 03 Recording follow-up): about 0.2 credit,
   needs a separate yes. Compare against the four rules; adjust once if needed.
5. The 6 existing drafts from the first run are overwritten only when the user approves a
   re-run of those rows.

---
**Approval:** do not build until the user gives an unambiguous "go" on this whole plan.

**2026-11-26, rows pruned (user request: "remove all rows that are not fully up to date", then "Not Ready (5 rows)").** Deleted rows 01, 04, 05, 06 and 09 in the Clay UI (select, then Actions, then Delete 5 rows). That is row 01 (Needs edit) and the four Fit-fail rows. An API read-back shows 5 rows left, all with Draft status "Ready": 02, 03, 07, 08 and 10. The seed file and tests still describe all 10 rows on purpose. To restore the others, re-import them from `python scripts/expected_event_followup.py --csv`.
