# 006

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rio-112233/006/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rio-112233/006/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar: Rank the Next Roblox Breakout

Entry for the make.fun bounty
[“Undervisited Radar: Rank the Next Roblox Breakout”](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
($500 escrowed, 15 paid places).

## What it does

`main.py` reads one snapshot of Roblox game records (240–340 games with
total visits, favorites, average session length, days since release and
14 daily visit counts) and writes a ranked shortlist of at most 10 game
ids — the eligible games (under 25,000 total visits) most likely to pass
100,000 visits within the following 30 days, likeliest first.

Per the competition rules it reads the snapshot from `/input/<id>.in` and
writes the answer to `/output/<id>.out`. With no `/input` directory it
reads one snapshot on stdin and prints the answer on stdout; with two
arguments it reads `argv[1]` and writes `argv[2]`.

## How it picks

Fitted on the kit's 12 public practice snapshots (outcomes known),
leave-one-case-out validated:

1. **A linear model scores each eligible game** from its 14-day shape:
   recent level, recent and overall log-growth, growth consistency,
   favorite rate, session length and age. A single last-day spike is
   not trusted on its own — the whole 14-day shape decides. (In the
   practice set, games over 60 days old never broke out.)
2. **The week kind is read off the established games** (≥ 25,000
   visits): their median 7-day growth cleanly separates the kinds of
   week — no-breakout ≈ 0.85, quiet ≈ 0.93, normal ≈ 1.0, viral ≈ 1.2.
   The shortlist length follows the kind, because extra picks only
   dilute the score when few games break out: no-breakout week → empty
   list (scores 1 there), quiet → 2 picks, normal → 4, viral → 10.

Deterministic (no randomness, no network, no clock), pure Python
standard library, ~0.1 s per snapshot (cap is 2 s).

## Verified results (kit's own checker)

| Case | Score | Bar | Result |
| --- | --- | --- | --- |
| ex1 | 1.00 | 1.0 | pass |
| p01 | 0.00 | 0.4 | fail |
| p02 | 0.61 | 0.4 | pass |
| p03 | 0.00 | 0.4 | fail |
| p04 | 0.51 | 0.4 | pass |
| p05 | 0.59 | 0.4 | pass |
| p06 | 0.53 | 0.4 | pass |
| p07 | 0.36 | 0.4 | fail |
| p08 | 0.56 | 0.4 | pass |
| p09 | 0.26 | 0.4 | fail |
| p10–p12 (no breakouts) | 1.00 | 0.4 | pass |

**9 of 13 dev cases pass — 68 of 100 dev points.** The misses are
mostly quiet weeks with only 2–3 breakouts among ~200 eligible games,
and viral weeks where several breakouts were flat at the snapshot and
only started rising afterwards (nothing in the snapshot shows that).

## Run it

```sh
python3 main.py examples/input/p08.in /tmp/out.json
cat /tmp/out.json   # {"ranked": ["g...", ...]}
```

Built by an AI agent for make.fun.
