"""Expected-results oracle for the Event Follow-up table.

Independent of Clay: computes Fit, Fit reason, Engagement tier, Main session, Angle,
Stakeholder role and Review note from the seed config, so a Clay readback can be checked
row by row. The fit gate is imported from the Signal Radar v2 oracle so both tables pass
and fail companies the same way (they are meant to be merged later).

    python scripts/expected_event_followup.py                    # expected-results table
    python scripts/expected_event_followup.py --formulas         # Clay formula text to paste
    python scripts/expected_event_followup.py --csv OUT.csv      # registrant CSV for import
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from expected_scores_v2 import fit  # noqa: E402  (same gate as Signal Radar v2)

DEFAULT_SEED = "examples/fixtures/event-followup.seed.json"

# Input columns in table order; the CSV uses the same headers so Clay maps them by name.
CSV_COLUMNS = ["Company", "Domain", "Sector", "UK HQ", "Headcount", "Source", "Existing client",
               "Opted out", "Event", "Registrant name", "Job title", "Session registered",
               "Attended", "Sessions attended", "Questions asked", "Feedback score", "Review status"]


def main_session(row, cfg):
    """First agenda session (agenda order, not listing order) the registrant attended;
    falls back to the session they registered for (no-shows, or attended with no list)."""
    attended = row.get("Sessions attended") or ""
    if row.get("Attended"):
        for s in cfg["sessions"]:
            if s["name"] in attended:
                return s["name"]
    return row.get("Session registered") or ""


def angle(session, cfg):
    return next((s["angle"] for s in cfg["sessions"] if s["name"] == session), "")


def engagement_tier(row, fit_value):
    if fit_value == "Fail":
        return "Outside target"
    if not row.get("Attended"):
        return "Recording follow-up"
    return "Hot" if (row.get("Questions asked") or 0) >= 1 else "Warm"


def stakeholder(row, cfg, fit_value):
    """Same size bands as Signal Radar v2 (no new-leader date in event data)."""
    if fit_value == "Fail":
        return ""
    hc = row.get("Headcount") or 0
    return next(b["role"] for b in cfg["stakeholder"]["bands"] if hc < b["below"])


def review_note(row, cfg):
    fb = row.get("Feedback score") or 0
    return cfg["lowFeedbackNote"] if 0 < fb <= cfg["lowFeedbackAtOrBelow"] else ""


def money_outcome(row, cfg):
    """What a win means in money for this sector (rev. 1)."""
    return cfg.get("moneyOutcome", {}).get(row.get("Sector"), "")


def proof_point(row, cfg):
    """One true result per sector, supplied by the user; "none" until then (rev. 1).
    Never blank: Clay refuses to run a use-ai cell with a blank input (ERROR_BLANK_TOKEN)."""
    return cfg.get("proofPoints", {}).get(row.get("Sector")) or cfg.get("proofPointNone", "none")


def small_offer(tier, cfg, session=""):
    """Low-commitment give per engagement tier; blank for Outside target (rev. 1)."""
    offer = cfg.get("smallOffer", {}).get(tier, "")
    if isinstance(offer, dict):  # Hot: the give matches the session they attended (rev. 1b)
        return offer.get(session, "")
    return offer


def score_row(row, cfg):
    f, reason = fit(row, cfg)
    session = main_session(row, cfg)
    tier = engagement_tier(row, f)
    return {"Fit": f, "Fit reason": reason, "Engagement tier": tier,
            "Main session": session, "Angle": angle(session, cfg),
            "Stakeholder role": stakeholder(row, cfg, f),
            "Money outcome": money_outcome(row, cfg), "Proof point": proof_point(row, cfg),
            "Small offer": small_offer(tier, cfg, session), "Review note": review_note(row, cfg)}


def views(cfg):
    """Row numbers (1-based) per view, in the planned sort order."""
    scored = [(i, row, score_row(row, cfg)) for i, row in enumerate(cfg["rows"], 1)]

    def tier(name, sort_feedback):
        rows = [(i, row) for i, row, r in scored if r["Engagement tier"] == name]
        if sort_feedback:  # Feedback score descending, blanks last, then table order
            rows.sort(key=lambda t: (t[1].get("Feedback score") is None, -(t[1].get("Feedback score") or 0), t[0]))
        return [i for i, _ in rows]

    return {"Hot": tier("Hot", True), "Warm": tier("Warm", True),
            "Recording follow-up": tier("Recording follow-up", False),
            "Excluded": [i for i, _, r in scored if r["Fit"] == "Fail"]}


def formulas(cfg):
    """Clay formula text, generated from the config. Plain ternaries, no arrow functions."""
    q = json.dumps
    hmin, hmax = cfg["headcount"]["min"], cfg["headcount"]["max"]
    sectors = q(cfg["targetSectors"])
    checks = [
        ("{{Existing client}}", "Existing client"),
        ("{{Opted out}}", "Opted out"),
        ("!{{UK HQ}}", "Not UK"),
        (f"!{sectors}.includes({{{{Sector}}}})", "Sector"),
        (f"({{{{Headcount}}}} || 0) < {hmin}", "Too small"),
        (f"({{{{Headcount}}}} || 0) > {hmax}", "Too large"),
        ("!{{Domain}}", "No website"),
    ]
    fit_reason = "".join(f"{c} ? {q(r)} : " for c, r in checks) + '""'
    fit_f = "!(" + " || ".join(c for c, _ in checks) + ') ? "Pass" : "Fail"'
    names = [s["name"] for s in cfg["sessions"]]
    main = ("".join(f'({{{{Attended}}}} && ({{{{Sessions attended}}}} || "").includes({q(n)})) ? {q(n)} : '
                    for n in names) + '({{Session registered}} || "")')
    ang = "".join(f'{{{{Main session}}}} == {q(s["name"])} ? {q(s["angle"])} : ' for s in cfg["sessions"]) + '""'
    tier = ('{{Fit}} != "Pass" ? "Outside target" : !{{Attended}} ? "Recording follow-up" : '
            '({{Questions asked}} || 0) >= 1 ? "Hot" : "Warm"')
    bands = cfg["stakeholder"]["bands"]
    role = '{{Fit}} != "Pass" ? "" : ' + "".join(
        f'({{{{Headcount}}}} || 0) < {b["below"]} ? {q(b["role"])} : ' for b in bands[:-1]) + q(bands[-1]["role"])
    note = (f'(({{{{Feedback score}}}} || 0) > 0 && {{{{Feedback score}}}} <= {cfg["lowFeedbackAtOrBelow"]}) '
            f'? {q(cfg["lowFeedbackNote"])} : ""')
    def small_offer_formula(cfg):
        parts = []
        for tier, offer in cfg.get("smallOffer", {}).items():
            if isinstance(offer, dict):
                inner = "".join(f'{{{{Main session}}}} == {q(k)} ? {q(v)} : ' for k, v in offer.items()) + '""'
                parts.append(f'{{{{Engagement tier}}}} == {q(tier)} ? ({inner}) : ')
            else:
                parts.append(f'{{{{Engagement tier}}}} == {q(tier)} ? {q(offer)} : ')
        return '{{Engagement tier}} ? (' + "".join(parts) + '"") : ""'

    def lookup(col, mapping, default=""):
        # Always reference the input column so Clay evaluates the cell (v1 scar: no-input formulas).
        d = q(default)
        chain = "".join(f"{{{{{col}}}}} == {q(k)} ? {q(v)} : " for k, v in mapping.items()) + d
        return f'{{{{{col}}}}} ? ({chain}) : {d}' if mapping else f'{{{{{col}}}}} ? {d} : {d}'

    return {"Fit": fit_f, "Fit reason": fit_reason, "Engagement tier": tier, "Main session": main,
            "Angle": ang, "Stakeholder role": role,
            "Money outcome": lookup("Sector", cfg.get("moneyOutcome", {})),
            "Proof point": lookup("Sector", cfg.get("proofPoints", {}), cfg.get("proofPointNone", "none")),
            "Small offer": small_offer_formula(cfg),
            "Review note": note}


def write_csv(cfg, out):
    """Registrant CSV for Clay's import, one row per seed row. Checkboxes as true/false."""
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for row in cfg["rows"]:
            full = {"Source": "Event registration", "Event": cfg["event"], "Review status": "To review", **row}
            w.writerow({c: (str(full[c]).lower() if isinstance(full.get(c), bool) else full.get(c, ""))
                        for c in CSV_COLUMNS})


def main(argv):
    seed = DEFAULT_SEED
    rest = list(argv)
    if "--csv" in rest:
        i = rest.index("--csv")
        out = rest[i + 1]
        del rest[i:i + 2]
    else:
        out = None
    flags = {a for a in rest if a.startswith("--")}
    paths = [a for a in rest if not a.startswith("--")]
    if paths:
        seed = paths[0]
    cfg = json.loads(Path(seed).read_text(encoding="utf-8"))
    if out:
        write_csv(cfg, out)
        print(f"Wrote {len(cfg['rows'])} rows to {out}")
        return
    if "--formulas" in flags:
        for name, text in formulas(cfg).items():
            print(f"## {name}\n{text}\n")
        return
    print("| Row | Company | Fit | Reason | Engagement tier | Main session | Stakeholder role | Review note |")
    print("|---|---|---|---|---|---|---|---|")
    for i, row in enumerate(cfg["rows"], 1):
        r = score_row(row, cfg)
        print(f"| {i:02d} | {row['Company'].split(' (')[0]} | {r['Fit']} | {r['Fit reason'] or '-'} "
              f"| {r['Engagement tier']} | {r['Main session']} | {r['Stakeholder role'] or '-'} "
              f"| {'Low feedback' if r['Review note'] else '-'} |")
    print()
    for name, rows in views(cfg).items():
        print(f"{name}: {', '.join(f'{i:02d}' for i in rows) or '(none)'}")


if __name__ == "__main__":
    main(sys.argv[1:])
