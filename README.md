# Showcase

Clay tables built with this repo. Each one has its own folder with the problem it solves, how the table works, real output from a test run, and links to the plan, test data and tests behind it.

Every build here runs on fictional companies (`.example` domains, "placeholder" names). No real prospects, customer data, workspace IDs or API keys appear in this folder.

| Build | For | What it does |
|---|---|---|
| [Signal Radar](signal-radar/README.md) | Small agencies and B2B teams doing outbound | Finds companies, scores them on public buying signals such as competitors bidding on their name, and builds a daily list of Hot accounts with an audit finding and a draft opener |
| [Event Follow-up](event-follow-up/README.md) | Agencies and B2B teams that run events or webinars | Sorts registrants by how engaged they were and drafts a short, sector-specific follow-up for each one, ready for a person to review |

## Run the checks yourself

Each build ships with an expected-results script and tests that need nothing but Python 3.11 or later. They don't use Clay or an API key:

```
python -m unittest discover tests
python scripts/expected_event_followup.py            # expected value of every formula column, row by row
python scripts/expected_event_followup.py --formulas # the Clay formula text
python scripts/expected_scores_v2.py examples/fixtures/signal-radar-v2.seed.json  # Signal Radar scores, row by row
```
