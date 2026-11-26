# Event Follow-up

**For:** agencies and B2B teams that run a conference, workshop or webinar and then follow up with everyone by hand.

**The problem:** after an event, the attendees who asked questions get the same email as the people who never showed up. By the time someone sorts the list, the warmest leads have gone cold.

**What the table does:** you import the registrant list. Clay checks whether each company is a fit, sorts people into engagement tiers, works out who to talk to, and drafts a three-line follow-up written for their sector and the session they cared about. A second AI step checks each draft against writing rules before a person sees it. Nothing is sent from Clay.

## How it works

```mermaid
flowchart LR
    A[Registrant CSV] --> B{Fit gate}
    B -- Fail --> X[Excluded view]
    B -- Pass --> C[Engagement tier]
    C --> D[Main session and angle]
    D --> E[Money outcome and small offer]
    E --> F[AI draft opener]
    F --> G[AI opener check]
    G --> H[Draft status: Ready or Needs edit]
    H --> I[Human review]
```

| Step | Column type | Logic |
|---|---|---|
| Fit gate | Formula | Pass only if UK based, in a target sector, 5 to 200 staff, has a website, is not an existing client and has not opted out. Same rules as the [Signal Radar](../signal-radar/README.md) table so the two can be merged later. |
| Engagement tier | Formula | **Hot:** attended and asked a question. **Warm:** attended. **Recording follow-up:** registered but did not attend. |
| Main session | Formula | The first session on the agenda they attended, or the one they registered for if they did not attend. |
| Stakeholder role | Formula | Founder or owner under 20 staff, owner or marketing manager under 50, head of marketing above that. |
| Money outcome | Formula | What a win means in money for their sector: new patient bookings, orders, enrolments, direct bookings and so on. |
| Small offer | Formula | A low-effort next step that matches the tier: a 2-minute recording for Hot, one slide for Warm, the marked-up recording for no-shows. |
| Draft opener | AI (saved, run per row) | Three lines, 38 words or fewer: the cost they are paying now, the cost of waiting, then a yes-or-no question about the small offer. |
| Opener check | AI | Fails drafts that invent facts, use dashes, or repeat line 1 in line 2. |
| Draft status | Formula | **Ready** only when the check passes and the word count is 45 or fewer. |
| Review status | Select | To review, Approved, Rejected, Sent, Replied or Meeting booked. A person moves each row along. |

There is one view per tier (Hot, Warm, Recording follow-up) plus an Excluded view, so each list can be worked separately.

## Sample output

These are real drafts from a test run on fictional companies. All five passed the opener check.

| Company (fictional) | Tier | Draft opener |
|---|---|---|
| Holiday cottages | Hot | Not knowing which paid search spend brings enquiries means paying for clicks that never become direct bookings. Meanwhile, guests in your busiest weeks may book through a rival instead. Want a 2-minute recording of where your spend goes? |
| Furniture store | Warm | Broad sofa searches can eat a modest ads budget before shoppers are ready to buy, leaving less spend to bring in sales. While you wait, nearby furniture shops can win the ready-to-buy searches you miss. Want the slide on prioritising high-intent furniture searches? |
| Online tea shop | Warm | When shoppers search Bath Online Tea Shop, a rival ad can take an order you'd already earned. Each week you wait, rivals get more chances to win repeat tea orders from those shoppers. Want the slide on protecting branded searches for tea shops? |
| Travel company | Recording follow-up | When Google's AI answers push travel ads down the page, the same paid search spend can bring fewer direct bookings. While you wait, rivals can win travellers who are ready to book direct. Want me to send the recording with the travel section marked? |
| Tutoring business | Recording follow-up | Broad tutoring searches can burn Google Ads budget on parents seeking subjects or year groups you don't teach. Meanwhile, nearby tutors can win enrolments from parents ready to choose support. Want the recording with the tutoring section marked? |

## How it was built and checked

- **Plan first.** The build followed a written plan that was approved before anything was created in Clay: [plan](../plans/2026-11-25-event-followup.md).
- **Test data.** 10 fictional registrants that cover every case: each tier, every reason a company fails the fit gate, a low feedback score and a no-show. [Seed file](../examples/fixtures/event-followup.seed.json).
- **Expected results.** A Python script works out what every formula column should say for each row, without using Clay, so the table can be checked row by row: [script](../scripts/expected_event_followup.py), [tests](../tests/test_event_followup.py).
- **Cost control.** Auto-run is off. The AI columns only run when a row is ready, and only for rows that pass the fit gate. The whole rewrite and test cycle used about 31 AI cells, roughly 3 Clay credits.

## Guardrails

- It never sends or schedules anything. Every draft waits for a person to approve it.
- No LinkedIn scraping and no paid data providers. It runs on the registrant list you already have.
- AI drafts may not invent facts. Proof points are left as "none" until there is a real, approved result to quote.

## Next phase

Option B links a Companies table to a Registrants table, so one company can have several attendees and more than one event. It also pulls attendance straight from the event platform instead of a CSV, and adds "attended our event" as a signal in the Signal Radar prospecting table.
