[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/adheyusuf230801-ship-it/btc-race-4h-20261201-1000-codex/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/adheyusuf230801-ship-it/btc-race-4h-20261201-1000-codex/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000)
Entry for [`btc-race-4h-20261201-1000`](https://make.fun/bounty/btc-race-4h-20261201-1000). Entries close December 2, 2026 at 10:00 UTC. Paper trading only.

# Staged trend and pullback BTC bot

An original, deterministic Python entry for make.fun's BTC scalp race. `main.py` uses only Python's standard library and the unmodified kit shim at `vendor/makefun_bars.py`. The bot reads closed bars, fills, and account state from stdin and emits protocol replies on stdout. It uses no network, clock, environment values, external data files, or randomness.

The strategy combines volatility-scaled EMA trend entries with rare deep-pullback entries. It stages purchases and sales over successive bars to limit impact, retains cash, exits weak trends early, and gives established winners more room. A trend must reset before another entry. An equity-loss circuit breaker disables the main allocation. Late in each repeating activity block, small orders make up any filled-trade shortfall; this explicitly costs money in quiet markets. Gaps and rejected orders can still affect race eligibility.

## Local grade

From the repository root:

```bash
node --require ./research/process_compat.cjs \
  /home/hatch/workspace/makefun/btc-race-4h-20261201-1000-kit/cli/makefun.mjs grade-local \
  --kit /home/hatch/workspace/makefun/btc-race-4h-20261201-1000-kit \
  --bot "$PWD" --driver process --worktree --save results/grade-final
```

`--worktree` grades uncommitted files. The host's Node reports a contradictory `spawnSync` EPERM even for successful child processes. The CLI-only compatibility preloader clears that error only when the child actually exits successfully; it preserves failed exits and does not run inside the bot. The kit is unchanged. On a host without this problem, omit `--require ./research/process_compat.cjs`.

## Results

Performance figures below come from actual kit `grade-local` output. USDC amounts are net after the replay's costs.

| Dev strategy | Net PnL (USDC) | Filled trades | Max drawdown | Fees (USDC) | PnL at doubled fees (USDC) |
|---|---:|---:|---:|---:|---:|
| This entry | +19.576469 | 135 | 0.6902029% | 6.202019 | +13.338604 |
| Buy-and-hold reference | +25.315108 | 1 | 3.3054878% | 0.810291 | +24.496038 |

The reference is an independently authored protocol implementation of buying on the first tradable batch and holding, graded with the same CLI. No baseline bot was copied into this entry.

This entry passed the local trading guardrails with no rejected orders. The CLI's two executions matched; L1 regrade reproduced byte for byte. The grade ran without transcripts, so submission/prize eligibility is not established. The process driver is unisolated, and the host runtime differs from the server runtime.

Summing the grader's hourly PnL blocks gives these consecutive segments of the **continuous full run**:

| Segment | Net PnL (USDC) |
|---|---:|
| First six hours | +2.084061 |
| Second six hours | +1.483025 |
| Third six hours | +15.602443 |
| Fourth six hours | +0.406940 |

These are not independent cold starts. Cold-start and rolling-window diagnostics are weaker; see `research/ROBUSTNESS.md`. The dev result does not establish a reliable live edge.

Raw official output is in `results/grade-final.log` and `results/grade-final/`; comparator output is in `results/buy-and-hold-reference.log`. Generated results remain local and are git-ignored. Offline research never runs from `main.py`.

Nothing was submitted and no git commit was created.

## Revision round: retain v1

**Decision: no v2 promoted; `main.py` remains byte-identical to v1.** The small screen tested 18 single-knob revisions and four combinations, plus the baseline. Every candidate was evaluated on the full 1,440 bars, all four independent cold-start 360-bar slices, and all 21 cold-start 240-bar windows spaced 60 bars apart. These are independent integer replay diagnostics, not additional official grades; the retained v1 was re-graded with the exact command above.

| Metric (USDC unless noted) | v1, retained | v2 candidate: smaller activity ticket | v2 candidate: smaller ticket + SLOW=80 |
|---|---:|---:|---:|
| Full-window net PnL | +19.576469 | +19.233410 | +20.145330 |
| Cold start 0–360 | +2.084061 | +2.102318 | +2.276209 |
| Cold start 360–720 | +0.277071 | +0.478786 | +1.198052 |
| Cold start 720–1080 | +8.942176 | +9.060196 | +9.060196 |
| Cold start 1080–1440 | -1.818630 | -1.656351 | -1.566500 |
| Positive cold-start slices | 3/4 | 3/4 | 3/4 |
| Rolling 240-bar median | -0.050615 | +0.054106 | -0.022217 |
| Rolling 240-bar worst | -3.629880 | -3.513407 | -3.513407 |
| Profitable rolling blocks | 10/21 (47.62%) | 11/21 (52.38%) | 10/21 (47.62%) |
| Minimum trades per rolling block | 22 | 22 | 22 |
| Full-window filled trades | 135 | 137 | 137 |
| Full-window max drawdown | 0.690203% | 0.664921% | 0.664817% |

The smaller activity ticket is 100,100,000 quote units rather than 110,000,000. Its positive rolling median is a modest improvement, but only one additional overlapping block becomes profitable, the fourth slice still loses more than $1, and full-window profit falls $0.343059 (1.75%). This is insufficient evidence of a clear robustness win. Adding SLOW=80 raises aggregate profit but leaves the rolling median negative and the positive-block count unchanged. Neither improves the number of positive slices. Larger exposure reaches +$24.002223 but worsens the rolling worst loss to -$4.045210; it was rejected. A 180-bar hold cap raises the median to +$0.435326 but cuts full profit to +$7.388285 and still yields only 11/21 profitable blocks.

No candidate meets the requested slice/rolling targets. V1 remains vulnerable to cold starts, quiet-market activity costs, and profit concentration in the strongest continuous six-hour segment (79.7% of full profit). These in-sample comparisons do not establish live robustness.

Reproduce the complete screen with `python3.13 research/revision.py`; candidate source is compiled in memory and never written to `main.py`. All per-window metrics, trade counts, drawdowns, and rejects are retained in `results/revision-sweep.json`, with a readable log alongside it. See `research/ROBUSTNESS.md` for the sweep scope and integrity checks.
