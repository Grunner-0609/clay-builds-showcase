# Signal Radar

**For:** small agencies and B2B teams that want a short daily list of companies worth contacting, without buying data or waiting for someone to upload a list.

**The problem:** most prospect lists are just firmographics. Everyone on them looks the same, so outreach is generic and timing is luck. The signals that show a company might need help, such as a competitor bidding on their name or a new marketing lead starting, are public, but nobody has time to check them by hand.

**What the table does:** companies come in from a source (Clay company search or Google Maps). Clay checks each one is a fit, scores it on public buying signals, and puts it in a tier. For Hot companies it writes a one-line audit finding and holds a draft opener for a person to approve. The person works one view each day: *Hot, not contacted*.

## How it works

```mermaid
flowchart LR
    A[Company source] --> B{Fit gate}
    B -- Fail --> X[Excluded view, with the reason]
    B -- Pass --> C[Public signals]
    C --> D[Points with decay]
    D --> E[Score and tier]
    E --> F[Top signal and angle]
    F --> G[AI audit headline]
    G --> H[AI draft opener]
    H --> I[Hot, not contacted view]
```

### Scoring

| Signal | Points | Kind |
|---|---|---|
| Competitors bid on their brand name | 30 | Ongoing |
| Thin paid coverage (under 50 paid keywords) | 20 | Ongoing |
| No paid search at all | 10 | Ongoing |
| New marketing leader | 25 | Event, halves every 14 days |
| Marketing role posted | 20 | Event, halves every 14 days |
| Ad change | 10 | Event, halves every 14 days |
| Site change | 10 | Event, halves every 14 days |

Three or more live signals multiply the total by 1.25. **Hot** is 50 or more and **Warm** is 25 to 49. Below that is **Watch**. A company that fails the fit gate always scores 0.

### Columns that matter

| Step | Column type | Logic |
|---|---|---|
| Fit gate | Formula | Pass only if UK based, in a target sector, 5 to 200 staff, has a website, is not an existing client and has not opted out. |
| Fit reason | Formula | The first check that failed, so every exclusion can be explained. |
| Points, Score, Tier | Formula | The table above, with event signals decaying against today's date. |
| Top signal and Angle | Formula | The strongest signal, turned into a theme that is safe to say to the customer. The raw signal never reaches the AI, so a draft can't say "we saw you're hiring". |
| Stakeholder role | Formula | A new marketing leader within 90 days comes first. Otherwise founder or owner under 20 staff, owner or marketing manager under 50, head of marketing above that. |
| Usable hook | Formula | A recent public news item about the company, used only if it is under 60 days old. |
| Audit headline | AI (saved, run per row) | One factual sentence from the brand-bidding data. Runs only for Hot companies that have at least one brand bidder. |
| Draft opener | AI (saved, run per row) | Short opener from the angle, audit headline, hook and stakeholder role. Runs only for Hot and Warm. |
| Contact, Owner, Last contacted, Review status | Workflow | Who to reach, who owns the account, and where it is in the pipeline. |

There are three views: **Hot, not contacted** (the daily list), **Pipeline** (every company that passes, by score) and **Excluded** (companies that failed the fit gate, with the reason).

## Sample output

These are from a test run on fictional companies. The two Hot companies:

| Company (fictional) | Score | Why it's Hot | Audit headline (AI) |
|---|---|---|---|
| Kitchen studio | 94 | Competitors bid on its name, thin paid coverage, and a new marketing lead started 5 days ago | Three competitors, including Placeholder Kitchens Ltd, appear on Google for Bath Kitchen Studio searches and use 30 paid keywords. |
| Estate lettings | 50 | Competitors bid on its name and its paid coverage is thin (10 keywords). Its recent award shortlist is kept as a hook for the opener. | One competitor, Placeholder Lets, appears on Google searches for Bath Estate Lettings, which has 10 paid keywords. |

Across the 10 test companies, 2 came out Hot, 2 Warm and 2 Watch. The other 4 were excluded: one existing client, one too small, one not UK based and one opted out.

## How it was built and checked

- **Plan first.** A written plan was approved before anything was created in Clay: [plan](../plans/2026-11-10-signal-radar-v2-self-sourcing.md).
- **Test data.** 10 fictional companies that cover every tier, every reason for exclusion, a tie between signals, and a news item too old to use: [seed file](../examples/fixtures/signal-radar-v2.seed.json).
- **Expected results.** A Python script scores every company without using Clay. The Clay table matched it on all 100 checked values (10 rows × 10 columns): [script](../scripts/expected_scores_v2.py), [tests](../tests/test_signal_radar_v2.py).
- **Config check.** The table's settings were read back from Clay and compared with the plan, and all 38 columns matched. All three views returned exactly the planned rows in the planned order.
- **Lessons recorded.** What worked, what broke and what to do differently next time: [build notes](../docs/learnings/2026-11-10-signal-radar-v2.md).

## Guardrails

- Public signals only. No website visitor tracking, no LinkedIn scraping and no paid data providers.
- The AI never sees how a signal was found, only a customer-safe angle.
- AI columns only run on rows that earn it, and auto-run is off.
- Nothing is sent. Every draft waits for a person.

## What's next

- In this proof of concept the signal columns hold typed-in test values. Next they get connected to real sources: brand-bidding and keyword data, job postings, ad libraries and a web research step that finds recent company news.
- The draft opener gets the same rewrite as the [Event Follow-up](../event-follow-up/README.md) build: a low-commitment offer, the cost of waiting, money in the customer's terms, and a sector-specific message.
- Event Follow-up uses the same fit gate, so people who attended an event can feed in as a first-party signal later.
