# Undervisited Radar

A program that reads one snapshot of Roblox game records and ranks the
games under 25,000 visits most likely to pass 100,000 visits within the
following 30 days.

## How it works

1. **Week kind.** The established games' (25,000+ visits) daily visits
   drift up in viral weeks and down in quiet ones. In a no-breakout week
   the drift is about 0.85–0.88, while quiet weeks sit near 0.98 and
   above — so when the drift is below 0.93 the program answers with an
   empty list instead of guessing.
2. **Per game.** It works on the active days only (from the first nonzero
   day) and drops one-day spikes (a day over 3x the median active day),
   so a single viral day cannot masquerade as growth. Level is the
   median of the last three active days; growth is the log-linear daily
   rate over the active days.
3. **Staying power.** Favorites share and session length scale how long
   growth lasts: persistence = 0.55 + 2·fav + 0.01·session, clipped to
   [0.4, 1.15]. Future visits are the exponential sum of the level
   growing at the persistence-scaled rate for 30 days. Brand-new
   launches with too little history to measure growth are projected
   flat at their level, scaled by the same quality factors.
4. **Emission.** Games are ranked by (visits + projected future) /
   100,000 and only those projected past 110% of the bar are emitted,
   at most 10 — so quiet weeks get short, high-confidence lists.

## Running

The grader runs `python3 main.py`, which reads the snapshot from
`/input/<id>.in` and writes `{"ranked": [...]}` to `/output/<id>.out`.
For convenience it also accepts `main.py <input> <output>`, a single
input path (answer on stdout), or a snapshot on stdin.

Deterministic, standard library only, no network, ~0.05 s per case.

## Local results (public examples)

12 of 13 dev cases pass at their bars (92/100 dev points): the example
and all three no-breakout weeks score 1.0; the only miss is practice
week p01 (0.387 vs the 0.4 bar), where the two breakouts are near-twin
new launches that no snapshot signal separates.
