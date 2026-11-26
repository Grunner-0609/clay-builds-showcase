# Learnings — Signal Radar v2 self-sourcing (2026-11-10)

Plan: [plans/2026-11-10-signal-radar-v2-self-sourcing.md](../../plans/2026-11-10-signal-radar-v2-self-sourcing.md) (rev. 1)
Outcome: **VERIFIED** (one check pending, see section 6) — config parity 1.0 (38/38,
`perfect_config_parity`) against an intended manifest built from the plan, seed config and
prompt text; all 10 seed rows match `scripts/expected_scores_v2.py` on 10 computed columns
(100/100 values); 3 views return exactly the planned rows and order; both `use-ai` columns
never run (empty runstatus, 0 cells with values, table `AUTO_RUN_ON:false`, both
`runAsButton:true`, credits unchanged).

## 1. Table / task summary
New table in the existing scratch workbook (v1 untouched). 26 input columns, 10 formulas
(fit gate + reason, public-signal points with decay to **today** via `Date.now()`, signal
count, score with ×1.25 for 3+ signals, tier, top signal, customer-safe angle, stakeholder
role, 60-day news hook), 2 `use-ai` columns (Audit headline, Draft opener), 7 field groups,
3 views (Hot not contacted / Pipeline / Excluded). 10 fictional rows, dates loaded relative
to the load day.

## 2. What worked
- **New table auto-run defaults to ON** (`AUTO_RUN_ON:true`). Turned off from the toolbar
  "Auto-run" control + confirm dialog *before* any AI column existed.
- **Add column → type** creates the column immediately with its name input focused; wait
  ~0.8 s before `ctrl+a` + typing or the name is lost.
- **Header menu → type submenu** (shows the current type, e.g. "Text ›") changes a column's
  data type, including formula columns to Number. Hover the item, then click the target via
  `find` ref.
- Select options: *Edit column* → **Add option** → edit the "New Option" textbox → **Save and
  don't run enrichments**.
- `use-ai` panel: switch to **Configure**; use case defaults to *Web research (Claygent)* —
  change to *Create or modify content* (model then defaults to GPT 6 Luna, Clay-managed,
  0.1/row). The column's own **Auto-run** switch in *Run settings* defaults ON — turn it off
  (gives `runAsButton:true`). Clay auto-names the column ("Competitor Paid", "Paid Search
  Outreach"); rename afterwards.
- `/` picker with **ungrouped** columns: the column is highlighted directly, Enter inserts it.
  A use-ai column can be inserted into another prompt (single entry, no sub-field).
- **View rename works via API:** `PATCH /v3/tables/:id/views/:viewId` with `{name}` → 200 and
  persisted (sort/filter still ignored there, as in v1).
- View field order/visibility via the per-field PATCH: 3 views × (37 moves + 38 visibility)
  ≈ 225 sequential calls; exceeds the 45 s JS tool limit but completes in the page — wait,
  then verify by readback.
- Field groups store members at `fieldGroupMap[gid].groupDetails.fields`.
- **"is empty" filter** exists for dates; stored as `{type:"EMPTY", fieldId}`.
- Records POST with `YYYY-MM-DD` strings for dates and option text for selects worked first
  time; formulas (including `Date.now()` ones) computed on insert.
- Readback saved without secrets: project in the browser to plan keys (drops
  `authAccountId`, rate rules, option ids/colours; keeps useCase/prompt/model bindings), then
  write; confirmed byte-identical with a SHA-256 of both sides.

## 3. What didn't work
- `ref` clicks use cached positions: a menu item ref found before the menu moved clicked the
  wrong item (Contact LinkedIn became Currency, Last contacted became Number). Re-`find`
  after every layout change, or read the current position from a fresh screenshot.
- Submenus close when the mouse crosses other items; `ArrowRight` didn't open them reliably.
- Filter column chooser is a search box: typing appends to "Created At" — `ctrl+a` first.

## 4. Mistakes I made
- Clicked stale refs (two wrong column types, fixed via the type submenu).
- Assumed the first rename typed into the new column name input; it hadn't focused yet.

## 5. Recommendations for the next agent
- Turn table auto-run off first thing on any new table.
- After creating any column, read the field list back and check name + type before moving on.
- Generate formulas from the seed config (`scratchpad` script) and paste them; keep the
  oracle in `scripts/` so the seed check is calculated, not hand-written.
- For the use-ai panel: Configure → use case → prompt via `/` → Run settings auto-run off →
  run condition → **Save** (never *Try on 5 rows*).

## 6. Open questions / pending
- **`Date.now()` recalculation** (plan verification step 5): unknown whether formula cells
  re-evaluate daily or only when a row changes. Check one row tomorrow; if values haven't
  moved, add a scheduled refresh to the sequence.
- Brand-bidding and other signal columns are typed placeholders; the real enrichment
  (Semrush, job postings, ad libraries, web research for hooks) is not connected.

## 7. Deviations from the approved plan
- None in structure. View names were set through the view API (approved view steps) rather
  than the UI. The 6 preset views remain; 3 of them were renamed and reused as the planned
  views (Default → Hot, not contacted; All rows → Pipeline; Non enrichment columns → Excluded).
