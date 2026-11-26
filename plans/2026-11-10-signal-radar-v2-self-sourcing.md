# Build Plan — Signal Radar v2 (self-sourcing)

> Status: **VERIFIED** (2026-11-10) — rev. 1 approved ("Go, build rev. 1"). Parity 1.0 (38/38), 100/100 seed values, 3 views exact, AI columns never run. Pending: next-day `Date.now()` recalculation check. Evidence: docs/learnings/2026-11-10-signal-radar-v2.md
> Builds on: the first Signal Radar proof of concept (v1) and its learnings.

## 1. Goal
A table that can find its own prospects instead of waiting for an uploaded list. Each week,
companies arrive from a source (Clay company search or Google Maps), are de-duplicated and
fit-checked, scored on **public** buying signals (brand bidding first), and the Hot ones
get a one-line audit finding and a draft opener for a human to approve. The user works one
view a day: *Hot, not yet contacted*.

This build tests the **structure and logic only**, with 10 fictional rows typed in as if a
source had produced them. No real source, enrichment or Semrush call is connected.

## 2. Source of truth
- [x] Net-new — designed from the goal above and the agreed 12-step sequence.
- Seed and scoring config: `examples/fixtures/signal-radar-v2.seed.json`.
- Expected results: `scripts/expected_scores_v2.py` (covered by `tests/test_scripts.py`).

## 3. Target shape
New table **Signal Radar v2** in the existing scratch workbook. The v1 table is not touched.

| # | Column | Type | Input / formula / prompt | Notes |
|---|--------|------|--------------------------|-------|
| 1 | Company | Text | Seed (later: source) | Fictional `(placeholder NN)` |
| 2 | Domain | Text | Seed | `.example` |
| 3 | Sector | Text | Seed | |
| 4 | UK HQ | Checkbox | Seed | |
| 5 | Headcount | Number | Seed | Fit: 5–200 |
| 6 | Source | Select | `Company search`, `Google Maps`, `Manual` | Where the row came from |
| 7 | Existing client | Checkbox | Seed (later: CRM lookup) | Exclusion |
| 8 | Opted out | Checkbox | Seed (later: suppression list) | Exclusion |
| 9 | Fit | Formula | `Pass` only if not client, not opted out, UK HQ, sector in list, headcount 5–200, has domain | Gate |
| 10 | Fit reason | Formula | First failing check: `Existing client`, `Opted out`, `Not UK`, `Sector`, `Too small`, `Too large`, `No website`; blank on Pass | Makes exclusions auditable |
| 11 | Brand bidders | Number | Seed (later: Semrush) | Competitors bidding on their brand name |
| 12 | Main competitor | Text | Seed (later: Semrush) | |
| 13 | Runs Google Ads | Checkbox | Seed (later: Semrush) | |
| 14 | Paid keywords | Number | Seed (later: Semrush) | Thin coverage = under 50 |
| 15 | New marketing leader | Date | Seed (later: job-change data) | 25 pts, decays |
| 16 | Marketing role posted | Date | Seed (later: job postings) | 20 pts, decays |
| 17 | Ad change | Date | Seed (later: ad libraries) | 10 pts, decays |
| 18 | Site change | Date | Seed (later: tech lookup) | 10 pts, decays |
| 19 | Points | Formula | Brand bidding 30 + Thin paid coverage 20 + No paid search 10 + decayed event points (`pts × 0.5^floor(days/14)`, days to **today**) | State signals don't decay |
| 20 | Signal count | Formula | Number of signals scoring above 0 | |
| 21 | Score | Formula | `0` if Fit = Fail, else `round((Points or 0) × (Signal count ≥ 3 ? 1.25 : 1))` | Multiplier folded in (v1 had a column) |
| 22 | Tier | Formula | Fail → `Outside target`; ≥ 50 `Hot`; 25–49 `Warm`; else `Watch` | |
| 23 | Top signal | Formula | Highest-scoring signal; tie → earlier in the order above; blank if none | |
| 24 | Angle | Formula | Lookup Top signal → customer-safe theme (see seed `signals[].angle`) | v1 learning |
| 25 | Stakeholder role | Formula | Fit = Fail → blank; New marketing leader within 90 days → `New marketing leader`; headcount < 20 → `Founder or owner`; < 50 → `Owner or marketing manager`; else `Head of marketing` | Who to look for (rev. 1) |
| 26 | Recent hook | Text | Seed (later: research column, see below) | One public, recent, business-related fact |
| 27 | Hook source | URL | Seed | Where the hook came from, for a human to check |
| 28 | Hook date | Date | Seed | |
| 29 | Usable hook | Formula | Recent hook only if Hook date is within 60 days; else blank | Stops stale news reaching the AI (rev. 1) |
| 30 | Audit headline | Action (`use-ai`) | One factual line from Company, Brand bidders, Main competitor, Paid keywords | **Saved, not run.** Runs only if Tier = Hot and Brand bidders ≥ 1 |
| 31 | Draft opener | Action (`use-ai`) | Company, Sector, Angle, Audit headline, Usable hook, Stakeholder role | **Saved, not run.** Runs only if Tier is Hot or Warm |
| 32 | Contact name | Text | Empty (later: people search) | |
| 33 | Contact title | Text | Empty (later: people search) | Checked against Stakeholder role |
| 34 | Contact LinkedIn | URL | Empty (later: people search) | For manual LinkedIn sends |
| 35 | Contact email | Text | Empty (later: email waterfall) | |
| 36 | Owner | Text | Empty | Who is working the account |
| 37 | Last contacted | Date | Empty | Feeds the daily view |
| 38 | Review status | Select | `To review`, `Approved`, `Rejected`, `Sent`, `Replied`, `Meeting booked` | Default `To review` |

**Rev. 1 (2026-11-10, after approval, re-approval needed):** added columns 25–29 and 33–34
for stakeholder targeting and news-based personalisation. In the real setup, a research
column (Claygent / web research) would fill Recent hook, Hook source and Hook date from the
company's own news page, blog, press coverage or public business social pages, and return
nothing rather than guess. It is **not built** here because fictional `.example` domains
have nothing to find; the three hook columns are seeded by hand for testing. LinkedIn posts
are excluded: scraping LinkedIn breaks its terms, and the providers that do it are paid
data providers (a non-goal).

v1 had 9 signal dates (4 of them first-party: pricing visit, paid click, event, LinkedIn
comment). v2 uses public signals only.

### Prompts (columns inserted with the `/` picker, not typed as `{{…}}`)
- **Audit headline:** "Write one factual sentence, under 20 words, for a paid search audit
  of [Company]: [Brand bidders] competitors, including [Main competitor], appear on Google
  when people search for their brand name, and they have [Paid keywords] paid keywords.
  Plain UK English, no hype, no advice. Output only the sentence."
- **Draft opener:** the v2 prompt that worked on v1 (Bath-based paid search agency; theme =
  Angle; line 1 an observation, line 2 a soft question; examples of good and bad). Changes:
  - it also reads Audit headline and may mention **public** search results directly;
  - if Usable hook is filled, line 1 opens with a short, genuine reference to it (e.g.
    congratulations on the new showroom) and links it to the theme; if blank, it ignores it;
  - tone follows Stakeholder role: founder-to-founder and plain for founders and owners,
    more specific about paid search for marketing leads;
  - never invent news, never mention personal life, and never suggest we know their
    behaviour, visits, clicks or plans.

### Views
- **Hot, not contacted** (main): Fit = Pass, Tier = Hot, Last contacted is empty; sort
  Score descending. Shows Company, Sector, Score, Top signal, Audit headline, Draft opener,
  Contact name, Owner, Review status.
- **Pipeline**: Fit = Pass, sort Score descending, all tiers.
- **Excluded**: Fit = Fail, shows Company and Fit reason.
- Clay's 6 preset views will also appear (UI creation), as in v1.

### Field groups
Account (1–8), Fit (9–10), Signals (11–18), Scoring (19–24), Message (25–26),
Personalisation (26–29), Workflow (32–38). Stakeholder role (25) joins Scoring.

### Seed rows and expected results
Event dates are loaded as "N days ago" relative to the load day. Expected values come from
`python scripts/expected_scores_v2.py`:

| Row | Company | Fit | Reason | Points | Signals | Score | Tier | Top signal | Stakeholder | Usable hook |
|---|---|---|---|---|---|---|---|---|---|---|
| 01 | Bath Kitchen Studio | Pass | – | 75 | 3 | 94 | Hot | Brand bidding | New marketing leader | Showroom news |
| 02 | Bath Physio Clinic | Pass | – | 30 | 2 | 30 | Warm | Marketing hire | Founder or owner | – |
| 03 | Bath Boutique Hotel | Pass | – | 35 | 2 | 35 | Warm | Brand bidding | Owner or marketing manager | Supper club news |
| 04 | Bath Accountants | Fail | Existing client | 30 | 1 | 0 | Outside target | Brand bidding | – | – |
| 05 | Bath Gift Shop | Fail | Too small | 20 | 2 | 0 | Outside target | No paid search (tie) | – | – |
| 06 | Bath Language Centre | Pass | – | 22.5 | 2 | 23 | Watch | Thin paid coverage | Owner or marketing manager | – |
| 07 | Bath Estate Lettings | Pass | – | 50 | 2 | 50 | Hot | Brand bidding | Founder or owner | Award shortlist |
| 08 | Bath Software House | Pass | – | 0 | 0 | 0 | Watch | (blank) | Head of marketing | – (90 days old) |
| 09 | Bath County Outfitters | Fail | Not UK | 75 | 3 | 0 | Outside target | Brand bidding | – | – |
| 10 | Bath Wine Bar | Fail | Opted out | 50 | 3 | 0 | Outside target | Brand bidding | – | – |

Hot, not contacted → rows 01, 07. Pipeline → 01, 07, 03, 02, 06, 08. Excluded → 04, 05, 09, 10.

## 4. Field mapping
Net-new, so there's nothing to clone. Clay generates every field ID; the build records a
name → ID map and the parity manifest is regenerated from the seed config (as in v1).

## 5. Endpoints used
| Step | Endpoint | Verified or Inferred? | Source |
|------|----------|-----------------------|--------|
| Read table, fields, views | `GET /v3/tables/:id` | Verified | v1 learnings |
| Read rows | `GET /v3/tables/:id/views/:viewId/records` | Verified | v1 learnings |
| Run-status check | `GET .../fields/runstatus` | Verified | v1 learnings |
| Seed rows | `POST /v3/tables/:id/records` | Verified — **needs your OK again** | v1 learnings |
| Column order / hidden | `PATCH .../views/:viewId/fields/:fieldId` | Verified — **needs your OK again** | v1 learnings |
| Field groups | `POST .../fields/group`, then rename | Verified — **needs your OK again** | v1 learnings |
| Create table, columns, prompts, sort, filter | Clay UI | Verified | v1 learnings |
| "Is empty" filter on Last contacted | Clay UI | **Inferred** | not tried yet |
| `Date.now()` inside a formula | Clay UI | **Inferred** | not tried yet |

## 6. Browser steps
- Create the table in the scratch workbook (UI).
- Every column via *Add column*. Click the raw formula editor by ref and check focus first.
  Switch number formulas to Number in *Edit column*.
- AI prompts: insert columns with `/`, press Down before Enter for grouped columns, then check
  the bound `data-id` chips. Save with **Save**, never *Try on 5 rows*. Leave auto-run off.
- Set sort and filters for the 3 views in the UI (the view PATCH ignores them).

## 7. Risks from learnings
| Risk (v1 scar) | How this plan avoids it |
|---|---|
| Arrow functions rejected | Plain ternary sums, as in v1 |
| Ctrl+A doesn't clear the formula editor | Ctrl+Home, Ctrl+Shift+End, Delete |
| Typing into the AI formula-generator box | Click the raw editor by ref; check `activeElement` |
| `{{…}}` typed in a prompt stays literal | `/` picker only, chips checked |
| `/` + Enter inserts a whole column group | Down first; check chip IDs |
| Formulas with all-empty inputs aren't evaluated | Guard with `|| 0`; Signal count also guarded |
| Prompt leaks how we know | Angle column only; raw Top signal never reaches the AI |
| View PATCH ignores sort and filter | Set them in the UI |
| **New:** `Date.now()` may only recalculate when a row changes, not daily | Test it. If confirmed, add a weekly refresh (re-run formulas) to the sequence and record it in learnings |
| **New:** unchecked checkboxes may read as empty rather than false | Use `!{{x}}` / truthiness, never `== false` |

## 8. Non-goals
- No real companies, contacts or client data; all 10 rows are fictional.
- No source connected (company search, Google Maps), no Semrush, job, tech or contact
  enrichment, no paid data providers. The signal columns are typed-in placeholders for what
  those would return.
- No visitor identification and no first-party signals.
- No People table or people search yet; the contact columns stay empty.
- No news or social research column yet (nothing to find for fictional companies), and no
  LinkedIn post scraping at any stage.
- No sending, sequencing, CRM push or LinkedIn automation.
- No AI runs during the build: both `use-ai` columns are saved only. An optional 2-row test
  afterwards needs a separate yes (about 0.1 credit per cell).
- The v1 table stays as it is.

## 9. Verification plan
1. Fresh readback → redact → project → `score_clay_parity.py` against a manifest
   regenerated from the seed config. Target: 1.0 over 38 columns.
2. Seed check: all 10 rows match `expected_scores_v2.py` on Fit, Fit reason, Score, Tier,
   Top signal, Angle, Stakeholder role and Usable hook (scored on the load day).
3. Views: row membership and order match section 3.
4. AI columns: runstatus empty, 0 cells with values, table auto-run off, both columns
   `runAsButton: true`.
5. `Date.now()` recalculation: re-read one row a day later. Record the result in learnings.
6. Stop condition: perfect parity, or an evidence-backed blocker.

## 10. Step order
1. Create table **Signal Radar v2** in the scratch workbook (UI).
2. Input columns 1–8, 11–18, 26–28 and 32–38.
3. Formulas 9, 10, 19–25 and 29, in dependency order; check each on an empty table.
4. Audit headline, then Draft opener (`use-ai`): save without running; check auto-run off.
5. Load the 10 seed rows (records API, if you approve).
6. Seed check against the calculator.
7. Field groups and column order (API, if you approve), then the 3 views' sort and filters (UI).
8. Readback, parity score, AI run check.
9. Write `docs/learnings/2026-11-10-signal-radar-v2.md`, mark this plan VERIFIED, and
   commit to the private repo once you say so.

---
**Approval:** do not build until the user gives an unambiguous "go" on this whole plan.
