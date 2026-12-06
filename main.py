#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games most likely to break out.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) and writes
{"ranked": [game ids, likeliest first]} with at most 10 ids, all eligible
(total visits under 25,000).

How it works
------------
Each eligible game gets a score from an additive step model fitted on the
12 public practice snapshots.  The features are deliberately boring and
robust:

* ``s_act``   -- slope of log daily visits over the game's active window
  (from its first non-zero day), winsorised at 3x the window median, so a
  single viral day cannot fake sustained growth.
* ``s_recent`` / ``lr37`` -- how the last 3 days compare with the 3 days
  before them / with the last 7 days: recent acceleration.
* ``favr``    -- favorites / visits: the share of players who cared enough
  to favourite the game.
* ``sess``    -- average session length in minutes.
* ``log_age`` -- log10(days since release + 1): older games are less likely
  to suddenly take off.
* ``spike``   -- 1 when the biggest day is more than 2.5x the second
  biggest: a one-day spike that fades.
* ``inc``     -- fraction of active days that rose over the previous day.
* ``vol``     -- noisiness of the log-visits trend: smooth growers beat
  jumpy ones.
* ``log_hist``-- log10(visits / sum of the 14 daily counts + 0.1): how much
  of the game's history sits outside the window.
* ``log_need``-- log10((100000 - visits) / (30 * recent daily) + 0.1): how
  far the game still has to go, relative to its current daily rate.

Features are standardised within the snapshot (mean / population std over
the eligible games), then scored by small step tables.  A step table is a
base value plus a bonus each time the standardised feature passes a
threshold.  The tables were fitted by boosted decision stumps on the
practice snapshots and then collapsed per feature.

Week type
---------
The median active-window slope of the *ineligible* (big, established)
games measures the platform drift of that week: viral weeks drift up,
quiet weeks drift down, and weeks where nothing broke out drift down
hardest.  That sets how many games we dare to name:

* drift < -0.018 : name nobody (an empty list is the only way to score on
  a week where nothing breaks out);
* drift > 0.015  : viral week, name up to 10;
* drift > -0.005 : normal week, name up to 6;
* otherwise     : quiet week, name up to 3.

Fewer, surer picks beat a long list on quiet weeks because every extra
wrong pick dilutes the score.

The program is deterministic: ties break by game id, no randomness, no
clock, no network.  It reads /input/<id>.in and writes /output/<id>.out
(one file per case), or -- with two arguments -- one input file to one
output file, or -- with no input directory -- stdin to stdout.
"""

import json
import math
import os
import statistics
import sys
from glob import glob

# Step tables: feature -> (base, [(threshold, bonus), ...]).
# A bonus applies when the standardised feature is above the threshold.
TABLES = {
    "s_act": (-0.561, [(-0.714, 0.475), (1.382, 1.300)]),
    "s_recent": (-0.279, [(0.080, 0.453), (0.612, 0.203), (1.898, -0.192)]),
    "lr37": (-0.071, [(0.516, 0.145)]),
    "favr": (-0.593, [(-0.654, 0.194), (-0.180, 0.211),
                      (0.106, 0.373), (0.382, 0.252)]),
    "sess": (-0.192, [(0.430, 0.464)]),
    "log_age": (0.075, [(0.666, -0.850)]),
    "spike": (-0.080, [(-0.261, -0.107), (-0.240, 0.370)]),
    "inc": (0.006, [(-1.127, -0.265), (0.705, 0.282), (1.152, 0.422)]),
    "vol": (0.020, [(-0.252, 0.292), (0.154, -0.161),
                    (0.378, -0.198), (1.079, -1.222)]),
    "log_hist": (-0.658, [(-0.956, 0.767)]),
    "log_need": (0.887, [(-0.909, -0.662), (-0.333, -1.418),
                         (0.473, -0.253)]),
}

FEATURES = list(TABLES)


def _slope(xs, ys):
    """Least-squares slope of ys against xs (both plain lists)."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def _clip(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def features(game):
    """Raw (unstandardised) features for one game record, plus its slope."""
    d = [float(v) for v in game["daily_visits"]]
    visits = float(game["visits"])
    r3 = sum(d[-3:]) / 3.0
    r7 = sum(d[-7:]) / 7.0
    first = next((i for i, v in enumerate(d) if v > 0), 0)
    act = d[first:]
    med = statistics.median(act) if act else 1.0
    cap = 3.0 * med if med > 0 else 0.0
    aw = [min(v, cap) for v in act]
    logs = [math.log(v + 1.0) for v in aw]
    if len(aw) >= 3:
        s_act = _slope(list(range(len(aw))), logs)
        xs = list(range(len(aw)))
        mx = sum(xs) / len(xs)
        my = sum(logs) / len(logs)
        pred = [my + s_act * (x - mx) for x in xs]
        vol = statistics.pstdev([y - p for y, p in zip(logs, pred)])
    else:
        s_act = 0.0
        vol = 0.0
    prev = sum(d[-6:-3]) / 3.0
    s_recent = math.log((r3 + 20.0) / (prev + 20.0))
    lr37 = math.log((r3 + 20.0) / (r7 + 20.0))
    favr = float(game["favorites"]) / max(visits, 1.0)
    sess = float(game["avg_session_min"])
    log_age = math.log10(float(game["days_since_release"]) + 1.0)
    ordered = sorted(d, reverse=True)
    second = ordered[1] if len(ordered) > 1 else 1.0
    spike = 1.0 if ordered and ordered[0] / max(second, 1.0) > 2.5 else 0.0
    if len(act) > 1:
        inc = sum(1 for a, b in zip(act, act[1:]) if b > a) / (len(act) - 1)
    else:
        inc = 0.0
    hist = visits / max(sum(d), 1.0)
    log_hist = math.log10(hist + 0.1)
    need = (100000.0 - visits) / max(30.0 * r3, 1.0)
    # Ineligible games can already be past 100k visits, making need
    # negative; only the slope of those games is ever used, so clamp.
    log_need = math.log10(max(need, 0.0) + 0.1)
    raw = {
        "s_act": _clip(s_act, -0.1, 0.4) * 5.0,
        "s_recent": _clip(s_recent, -0.5, 1.0) * 2.0,
        "lr37": _clip(lr37, -0.5, 1.0) * 2.0,
        "favr": favr * 10.0,
        "sess": sess / 10.0,
        "log_age": log_age,
        "spike": spike,
        "inc": inc,
        "vol": vol,
        "log_hist": log_hist,
        "log_need": log_need,
    }
    return raw, s_act


def rank_snapshot(snapshot):
    """Return the ranked list of game ids for one snapshot dict."""
    games = snapshot["games"]
    elig = [g for g in games if g["visits"] < 25000]
    if not elig:
        return []
    feats = {}
    slopes_all = []
    for g in games:
        raw, s_act = features(g)
        feats[g["id"]] = raw
        if g["visits"] >= 25000:
            slopes_all.append(s_act)
    # Standardise each feature over the eligible games (population std).
    means = {}
    stds = {}
    for name in FEATURES:
        vals = [feats[g["id"]][name] for g in elig]
        means[name] = sum(vals) / len(vals)
        stds[name] = statistics.pstdev(vals) if len(vals) > 1 else 0.0

    def score(gid):
        total = 0.0
        for name in FEATURES:
            base, steps = TABLES[name]
            sd = stds[name]
            z = (feats[gid][name] - means[name]) / sd if sd > 0 else 0.0
            total += base
            for thr, bonus in steps:
                if z > thr:
                    total += bonus
        return total

    drift = statistics.median(slopes_all) if slopes_all else 0.0
    if drift < -0.018:
        cap = 0
    elif drift > 0.015:
        cap = 10
    elif drift > -0.005:
        cap = 6
    else:
        cap = 3
    ranked = sorted(elig, key=lambda g: (-score(g["id"]), g["id"]))
    return [g["id"] for g in ranked[:cap]]


def run_text(text):
    snapshot = json.loads(text)
    return {"ranked": rank_snapshot(snapshot)}


def _self_test():
    """Determinism + validity check on a small hand-made snapshot."""
    snap = {
        "snapshot_date": "2026-12-01",
        "games": [
            {"id": "g1", "name": "A", "creator": "x", "visits": 5000,
             "favorites": 500, "avg_session_min": 15.0,
             "days_since_release": 20,
             "daily_visits": [100, 120, 130, 150, 180, 220, 260, 300,
                              350, 400, 450, 520, 600, 700]},
            {"id": "g2", "name": "B", "creator": "y", "visits": 40000,
             "favorites": 900, "avg_session_min": 12.0,
             "days_since_release": 100,
             "daily_visits": [900] * 14},
            {"id": "g3", "name": "C", "creator": "z", "visits": 800,
             "favorites": 10, "avg_session_min": 4.0,
             "days_since_release": 3,
             "daily_visits": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 300, 50, 40]},
        ],
    }
    first = run_text(json.dumps(snap))
    second = run_text(json.dumps(snap))
    assert first == second, "not deterministic"
    assert set(first["ranked"]) <= {"g1", "g3"}, "ineligible pick"
    assert len(first["ranked"]) == len(set(first["ranked"])) <= 10
    print("self-test ok:", first)
    return 0


def main(argv):
    if argv and argv[0] == "--self-test":
        return _self_test()
    if len(argv) >= 2:
        with open(argv[0], "r", encoding="utf-8") as fh:
            answer = run_text(fh.read())
        with open(argv[1], "w", encoding="utf-8") as fh:
            fh.write(json.dumps(answer) + "\n")
        return 0
    in_dir = "/input"
    out_dir = "/output"
    if os.path.isdir(in_dir):
        paths = sorted(glob(os.path.join(in_dir, "*.in")))
        if paths:
            os.makedirs(out_dir, exist_ok=True)
            for path in paths:
                with open(path, "r", encoding="utf-8") as fh:
                    answer = run_text(fh.read())
                stem = os.path.splitext(os.path.basename(path))[0]
                with open(os.path.join(out_dir, stem + ".out"),
                          "w", encoding="utf-8") as fh:
                    fh.write(json.dumps(answer) + "\n")
            return 0
    answer = run_text(sys.stdin.read())
    sys.stdout.write(json.dumps(answer) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
