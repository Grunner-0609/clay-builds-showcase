"""Expected-score oracle for Signal Radar v2 (self-sourcing).

Independent of Clay: computes Fit, Fit reason, Points, Signal count, Score, Tier,
Top signal and Angle from the seed config, so a Clay readback can be checked row by row.

    python scripts/expected_scores_v2.py examples/fixtures/signal-radar-v2.seed.json
"""
import json
import math
import sys
from pathlib import Path


def js_round(x):
    return math.floor(x + 0.5)


def fit(row, cfg):
    """Return (Fit, Fit reason). Reason is the first failing check, in this order."""
    hc = row.get("Headcount") or 0
    checks = [
        (not row.get("Existing client"), "Existing client"),
        (not row.get("Opted out"), "Opted out"),
        (bool(row.get("UK HQ")), "Not UK"),
        (row.get("Sector") in cfg["targetSectors"], "Sector"),
        (hc >= cfg["headcount"]["min"], "Too small"),
        (hc <= cfg["headcount"]["max"], "Too large"),
        (bool(row.get("Domain")), "No website"),
    ]
    for ok, reason in checks:
        if not ok:
            return "Fail", reason
    return "Pass", ""


def signal_terms(row, cfg):
    """Points per signal in column order (ties go to the earlier signal)."""
    runs_ads = bool(row.get("Runs Google Ads"))
    kw = row.get("Paid keywords") or 0
    state = {
        "Brand bidding": (row.get("Brand bidders") or 0) >= 1,
        "Thin paid coverage": runs_ads and kw < cfg["thinPaidKeywordsBelow"],
        "No paid search": not runs_ads,
    }
    days_ago = row.get("daysAgo", {})
    terms = []
    for s in cfg["signals"]:
        if s["kind"] == "state":
            pts = s["points"] if state[s["name"]] else 0
        else:
            d = days_ago.get(s["column"])
            pts = 0 if d is None else s["points"] * 0.5 ** math.floor(max(0, d) / cfg["halfLifeDays"])
        terms.append((s["name"], pts, s["angle"]))
    return terms


def score_row(row, cfg):
    f, reason = fit(row, cfg)
    terms = signal_terms(row, cfg)
    points = sum(p for _, p, _ in terms)
    count = sum(1 for _, p, _ in terms if p > 0)
    mult = cfg["multiplier"]["value"] if count >= cfg["multiplier"]["minSignals"] else 1
    score = 0 if f == "Fail" else js_round(points * mult)
    if f == "Fail":
        tier = "Outside target"
    elif score >= cfg["tiers"]["hot"]:
        tier = "Hot"
    elif score >= cfg["tiers"]["warm"]:
        tier = "Warm"
    else:
        tier = "Watch"
    best = max((p for _, p, _ in terms), default=0)
    top, angle = ("", "")
    if best > 0:
        top, _, angle = next(t for t in terms if t[1] == best)
    return {"Fit": f, "Fit reason": reason, "Points": points, "Signal count": count,
            "Score": score, "Tier": tier, "Top signal": top, "Angle": angle,
            "Stakeholder role": stakeholder(row, cfg, f), "Usable hook": usable_hook(row, cfg)}


def usable_hook(row, cfg):
    """The hook text only if it has a date within hookFreshDays; otherwise blank."""
    d = row.get("daysAgo", {}).get("Hook date")
    if not row.get("Recent hook") or d is None or d > cfg["hookFreshDays"]:
        return ""
    return row["Recent hook"]


def stakeholder(row, cfg, fit_value):
    """Who to contact: a recent new marketing leader first, otherwise by company size."""
    if fit_value == "Fail":
        return ""
    rules = cfg["stakeholder"]
    d = row.get("daysAgo", {}).get("New marketing leader")
    if d is not None and d <= rules["newLeaderWithinDays"]:
        return rules["newLeaderRole"]
    hc = row.get("Headcount") or 0
    return next(b["role"] for b in rules["bands"] if hc < b["below"])


def main(path):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    print("| Row | Fit | Reason | Points | Signals | Score | Tier | Top signal |")
    print("|---|---|---|---|---|---|---|---|")
    for i, row in enumerate(cfg["rows"], 1):
        r = score_row(row, cfg)
        print(f"| {i:02d} | {r['Fit']} | {r['Fit reason'] or '-'} | {r['Points']:g} | {r['Signal count']} "
              f"| {r['Score']} | {r['Tier']} | {r['Top signal'] or '(blank)'} |")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "examples/fixtures/signal-radar-v2.seed.json")
