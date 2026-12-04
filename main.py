"""Undervisited Radar: rank the Roblox games most likely to pass 100k visits.

Model (fitted on the 12 public practice weeks):
  * Week kind: the established games' (visits >= 25000) total daily visits
    drift from the first 3 days to the last 3. No-breakout weeks drift
    ~0.85-0.88, quiet weeks ~0.98+, so drift below 0.93 means "nothing
    will break out" and we answer with an empty list.
  * Per game, work on the active days only (from the first nonzero day)
    and drop one-day spikes (a day over 3x the median active day), so a
    single viral day cannot masquerade as growth.
  * Level L is the median of the last three active days; r is the
    log-linear daily growth rate over the active days.
  * Staying power (favorites share, session length) scales how long
    the growth lasts: persistence = 0.55 + 2*fav + 0.01*session,
    clipped to [0.4, 1.15]. Future visits over 30 days are the
    exponential sum L * exp(r*persistence*t); a game with no
    measurable growth is projected flat.
  * Brand-new launches (fewer than 4 active days) have no growth
    estimate: project them flat at their level, scaled by the same
    quality factors.
  * Rank by (visits + projected future) / 100000 and emit only games
    projected past 110% of the bar (score >= 1.2), at most 10, so
    quiet weeks emit short, high-confidence lists.
Deterministic, stdlib only, no network, no wall clock.
"""

import json
import math
import os
import statistics
import sys

GATE = 0.93
EMIT = 1.2
PERS_BASE = 0.55
PERS_FAV = 2.0
PERS_SESS = 0.01
RCAP = 0.20
TARGET = 100000
ELIGIBLE = 25000


def platform_drift(games):
    """Last-3-days / first-3-days total daily visits of established games."""
    first = 0
    last = 0
    for g in games:
        d = g.get("daily_visits") or []
        if g.get("visits", 0) >= ELIGIBLE and len(d) >= 3:
            first += sum(d[:3])
            last += sum(d[-3:])
    if first <= 0:
        return 1.0
    return last / first


def active_days(game):
    d = game.get("daily_visits") or []
    start = 0
    while start < len(d) and d[start] <= 0:
        start += 1
    return d[start:]


def level_and_growth(game):
    """Return (level, daily log growth rate or None, active-day count)."""
    act = active_days(game)
    if not act:
        return 0.0, None, 0
    med = statistics.median(act)
    if med > 0:
        trimmed = [v for v in act if v <= 3 * med]
        if len(trimmed) < 3:
            trimmed = act
    else:
        trimmed = act
    level = float(statistics.median(trimmed[-3:]))
    if len(trimmed) < 4:
        return level, None, len(act)
    n = len(trimmed)
    xs = list(range(n))
    ys = [math.log(v + 5) for v in trimmed]
    mx = sum(xs) / n
    my = sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return level, 0.0, len(act)
    rate = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    return level, rate, len(act)


def quality(game):
    visits = max(1, game.get("visits", 0))
    fav = game.get("favorites", 0) / visits
    sess = float(game.get("avg_session_min", 0) or 0)
    return fav, sess


def projected_total(game):
    """Projected visits 30 days after the snapshot."""
    level, rate, _n = level_and_growth(game)
    if level <= 0:
        return float(game.get("visits", 0))
    fav, sess = quality(game)
    if rate is None:
        # Launch with too little history to measure growth: flat
        # projection, scaled by the same quality factors.
        mult = 0.6 + 2.0 * fav + 0.02 * sess
        future = level * 30.0 * mult
    else:
        pers = PERS_BASE + PERS_FAV * fav + PERS_SESS * sess
        pers = max(0.4, min(1.15, pers))
        eff = max(-0.03, min(RCAP, rate)) * pers
        if eff > 0.002:
            future = 0.0
            for t in range(1, 31):
                future += level * math.exp(eff * t)
        else:
            future = level * 30.0 * max(0.2, 1.0 + eff * 15.0)
    return float(game.get("visits", 0)) + future


def rank(snapshot):
    games = snapshot.get("games") or []
    if platform_drift(games) < GATE:
        return []
    scored = []
    for g in games:
        if g.get("visits", 0) >= ELIGIBLE:
            continue
        score = projected_total(g) / TARGET
        if score >= EMIT:
            scored.append((-score, str(g["id"])))
    scored.sort()
    return [gid for _s, gid in scored[:10]]


def read_input(argv):
    """Return (snapshot, out_path or None)."""
    if len(argv) >= 3:
        with open(argv[1], "r", encoding="utf-8") as f:
            return json.load(f), argv[2]
    if len(argv) == 2:
        with open(argv[1], "r", encoding="utf-8") as f:
            return json.load(f), None
    try:
        names = sorted(n for n in os.listdir("/input") if n.endswith(".in"))
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join("/input", name), "r", encoding="utf-8") as f:
            snap = json.load(f)
        return snap, os.path.join("/output", name[:-3] + ".out")
    return json.load(sys.stdin), None


def main():
    try:
        snapshot, out_path = read_input(sys.argv)
        ranked = rank(snapshot)
    except Exception:
        ranked = []
        out_path = None
        if len(sys.argv) >= 3:
            out_path = sys.argv[2]
    text = json.dumps({"ranked": ranked})
    if out_path:
        parent = os.path.dirname(out_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
