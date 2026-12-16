# Grand Prix

Top-down F1 racer, moved out of `classic/` into its own folder (Dec 2026) so it can grow.

- Uses the same localStorage keys as the classic arcade (`tucker_roster_v1`, `tucker_stats_v1`), so players and lap records carry across.
- Garage data lives in `gp_garage_v1`: per player `coins`, `earned`, `engine`, `aero`, `tyres` (0 to 5) and `livery` (`main`, `second`, `pattern`, `helmet`).

## Phase 1: coins, upgrades, garage

- Coins per race: place pay 100 / 60 / 40 / 25, times difficulty (easy 1, medium 1.5, hard 2.2) and laps (1: 0.6, 3: 1, 5: 1.4, 10: 2.2). Bonuses: fastest lap 20, overtakes 5 each (max 6, a place must be held for 1 second), clean race 25, personal best 15.
- Upgrade prices: 80, 160, 280, 450, 700 per level.
- Engine: top speed 0.93 to 1.08 of the old car, acceleration 0.92 to 1.17. Stock is a little slower than the old fixed car on purpose.
- Aero: high-speed grip fade cut by up to half, costs up to 2% top speed.
- Tyres: grip up to +17.5%, brakes up to +30%, half the slowdown after running off track.
- AI cars stay stock; their pace is set by difficulty as before.
- Livery: the yellow car sprite is recoloured at runtime (saturated yellow body pixels take the new paint, shaded by their brightness). Patterns are masks in sprite space (`gpPatternAt`).

## Tracks and tarmac (Dec 2026)

- Gauntlet redesigned (night race): long main straight, hairpin T1, climb to the top-right, esses along the top, long left side with a chicane, final corner onto the straight. The old hand-placed tyre dividers (one stuck into the final run) are gone.
- Verge data (road edges, kerbs, gravel) for a track comes from `tools/gen_track.py points.json out.json`, which also reports the tightest corner (keep it above about 85) and the closest gap between separate parts of the track (keep it above about 240, or there's no room for a wall).
- Road surface: `gpPaintTarmac` works out a racing line (outside, apex, outside) and paints rubber, tyre marks, braking streaks, slide marks, edge dirt and patches along it. `GP.racingLine` keeps the result, ready for smarter AI later.

## Next (phase 2 ideas)

Championship tiers, DRS button, more tracks, race atmosphere, time trial with ghost car, achievement unlocks.
