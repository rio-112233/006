[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rio-112233/006/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rio-112233/006/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar: Rank the Next Roblox Breakout

Entry for the make.fun bounty
[“Undervisited Radar: Rank the Next Roblox Breakout”](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4).

`main.py` reads one snapshot of Roblox games and names the under-25,000-visit
games most likely to pass 100,000 visits within the next 30 days, likeliest
first. It writes `{"ranked": [...]}` with at most 10 ids.

## The idea in one paragraph

A breakout is not the game with the biggest day — that is usually a
one-day spike that fades. It is the game whose daily visits keep growing
smoothly, whose players favourite it and stay in long sessions, and which
still has far enough to go that the maths works. So each game is scored on
sustained growth (a winsorised log-trend over its active window, so a
single huge day cannot fake it), recent acceleration, favourites share,
session length, age, spike-ness, smoothness and how far it still needs to
climb. The scores come from small step tables fitted on the 12 public
practice snapshots, with features standardised inside each snapshot so a
viral week and a quiet week are judged on their own terms.

The week itself matters too. The median growth of the big, established
games shows which way the whole platform is drifting: on a week where the
drift is far down, nothing breaks out, so the program names nobody — an
empty list is the only answer that scores there. On a viral week it names
up to 10; on a normal week up to 6; on a quiet week only the 3 surest
picks, because every extra wrong pick dilutes the score.

## Running it

```sh
python3 main.py            # /input/<id>.in -> /output/<id>.out
python3 main.py in.json out.json   # one file to one file
cat snapshot.json | python3 main.py   # stdin -> stdout
python3 main.py --self-test
```

Standard library only, deterministic (ties break by game id), no network,
no clock: a snapshot of ~340 games runs in well under a second.

## Practice results

Scored with the kit's checker against the 12 public practice snapshots
(bar 0.4):

| case | score | picks | case | score | picks |
| ---- | ----- | ----- | ---- | ----- | ----- |
| p01 | 0.469 | 3 | p07 | 0.716 | 10 |
| p02 | 0.494 | 6 | p08 | 0.863 | 10 |
| p03 | 0.704 | 3 | p09 | 0.860 | 10 |
| p04 | 0.494 | 6 | p10 | 1.000 | 0 |
| p05 | 0.342 | 6 | p11 | 1.000 | 0 |
| p06 | 0.665 | 6 | p12 | 1.000 | 0 |

11 of 12 pass the 0.4 bar (mean 0.717); the three no-breakout weeks are
all caught by the drift gate and answered with an empty list. The public
example `ex1` scores 1.0. A leave-one-case-out check of the same model
(never trained on the case it is scored on) also passes 11 of 12, so the
result is not an artefact of fitting to the practice set.

## License

MIT — see [LICENSE](LICENSE).
