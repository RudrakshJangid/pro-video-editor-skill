# Data pipelines, ETL, analytics, and ML

Batch jobs, streaming, warehouses, notebooks, training and inference. The defining risk:
**these systems fail silently.** A web app throws a 500; a pipeline writes wrong numbers and
everything looks green. Debugging starts with making correctness visible.

---

## First move: find where the data stopped being right

Don't read the transformation code first. **Count and profile at every stage boundary.**

```sql
SELECT count(*) AS rows,
       count(DISTINCT id) AS ids,          -- rows > ids means duplicates
       count(*) FILTER (WHERE key IS NULL) AS null_keys,
       min(ts), max(ts)
FROM stage_n;
```

Run it for each stage in order. The first stage where the numbers stop making sense is your
bug's location. Specifically look for:

- **Row count drops** → an inner join that should be a left join, a filter matching more than
  intended, or `WHERE col != 'x'` silently dropping NULLs (NULL comparisons are never true).
- **Row count grows** → a join fanning out on a non-unique key. Check key uniqueness on *both*
  sides before blaming logic.
- **Nulls appear** → a failed cast, a missing join match, a renamed upstream column.
- **Time range wrong** → timezone conversion, a late-arriving-data window, or a partition filter.

---

## Symptom → likely cause

| Symptom | Look at |
|---|---|
| Numbers slightly off | Duplicates from a fan-out join; double counting; float accumulation; rounding at the wrong step; a filter applied after the aggregate |
| Numbers wildly off | Unit mismatch (cents vs. dollars, ms vs. s), wrong join key, cartesian product, aggregate over the wrong grain |
| Suddenly wrong today | **Schema drift** upstream — column renamed/retyped/dropped, a new enum value, a vendor API change. Diff today's schema against yesterday's |
| Missing recent data | Late arrival, watermark/partition boundary, a job that failed silently, or an upstream that stopped emitting |
| Duplicates after a retry | Non-idempotent write; no dedupe key; at-least-once delivery treated as exactly-once |
| Works on a sample, fails on full data | Memory/spill, skew (one key holding most rows), timeouts, an edge value not in the sample |
| Different results on each run | Nondeterminism — unordered reads, `LIMIT` without `ORDER BY`, parallelism, hash iteration, unseeded random, floating-point summation order |
| Backfill differs from the live run | Code changed since; the job reads "now" instead of the logical run date; late data present at backfill time but not originally |
| Encoding garbage | Mixed encodings, BOM, unescaped delimiters/newlines inside CSV fields, wrong quote char |

---

## The usual root causes

**Nulls and empties.** `NULL != NULL`, `NULL` propagates through arithmetic, `count(col)` skips
nulls while `count(*)` doesn't, empty string ≠ null, `NaN != NaN`. Most silent-wrong-number
bugs live here.

**Types.** Implicit casts truncating (string → int), integer division, floats for money,
timestamp-vs-date, timezone-naive datetimes compared against aware ones, ID columns read as
floats losing precision (a classic pandas/JSON failure), leading zeros stripped from codes.

**Time.** Timezone at ingest vs. storage vs. display; DST making a local day 23 or 25 hours;
event time vs. processing time; inclusive/exclusive window boundaries producing off-by-one-day
errors; running "yesterday's" job at 00:30 local.

**Joins and grain.** Always know the grain of each table (one row per what?). Verify join keys
are unique where you assume they are — `SELECT key, count(*) FROM t GROUP BY 1 HAVING count(*) > 1`
is a two-second check that prevents hours of confusion.

---

## Notebooks

- **Out-of-order execution is the #1 notebook bug.** A variable exists in memory from a cell you
  deleted or edited. Before trusting any result: *Restart kernel and run all*. If it doesn't
  reproduce, your conclusion is not real.
- Mutating a DataFrame in place makes cells non-rerunnable; keep transformations pure or
  re-read the source at the top.
- Chained pandas assignment (`SettingWithCopyWarning`) writes to a copy — the update silently
  doesn't happen. Don't suppress that warning; it's telling you the truth.
- Notebooks are for exploration; move anything load-bearing into a tested module.

---

## ML-specific

| Symptom | Look at |
|---|---|
| Great validation, terrible production | **Leakage** — a feature computed with future information, target encoded into an input, or the split done after preprocessing/on correlated rows |
| Loss is NaN | Learning rate, exploding gradients, division by zero, log of zero, unnormalized inputs, bad labels |
| Loss doesn't decrease | Labels shuffled relative to inputs, LR far too low/high, frozen params, wrong loss for the task |
| Can't reproduce a run | Unseeded RNG (set seeds for python/numpy/framework), nondeterministic GPU kernels, data order, library version drift |
| Works in training, wrong at inference | **Train/serve skew** — different preprocessing path, missing normalization stats, different feature order, model in train mode |
| Metrics look fine, users complain | You're measuring the wrong thing, or on a distribution that no longer matches reality (drift) |

Fastest ML sanity check: **overfit a single batch.** If the model can't drive loss to ~0 on 10
examples, the bug is in the code (data, labels, loss, gradients), not the hyperparameters.

---

## Make failures loud

The real fix for most pipeline bugs is to stop them from being silent:

- Assert invariants between stages: row counts within an expected range, key uniqueness, null
  rates, value domains, sum totals reconciling against a source of truth.
- Fail the job on schema mismatch instead of coercing.
- Snapshot small samples per stage for post-hoc comparison.
- Make jobs idempotent and re-runnable for a given logical date; then debugging is just
  "re-run that partition."
- Alert on distribution shifts, not only on hard errors — the wrong-but-plausible number is the
  expensive failure mode.
