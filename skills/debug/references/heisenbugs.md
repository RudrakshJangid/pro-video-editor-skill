# Flaky, racy, and environment-dependent bugs

Bugs that don't reproduce on demand. The strategy is always the same: **find the hidden
variable**. Something differs between the passing and failing run — you just haven't named it
yet. It is never actually random.

---

## Step 1: measure the failure rate

Before theorizing, quantify. "Sometimes" is not data.

```bash
for i in $(seq 1 50); do ./repro.sh >/dev/null 2>&1 || echo "FAIL $i"; done
npx vitest run path/to/test --repeat 100
pytest tests/test_x.py --count 100 -x          # pytest-repeat
go test -run TestX -count 100 -race ./...
```

The rate itself is a clue:

| Rate | Usually means |
|---|---|
| ~50% | A binary coin flip: two-element ordering, a race between exactly two things, a cached vs. cold path |
| ~1-5% | A narrow timing window, or dependence on a rare input/hash/clock boundary |
| ~1/N where N = test count | Ordering or shared-state pollution from one specific other test |
| Only first run / only reruns | Cache, DB state left behind, a file created on first run |
| Only under load or in parallel | Resource contention, connection pool, port collision, rate limit |

---

## Step 2: enumerate the hidden variables

Go down this list and check each against your case. One of them is your bug.

**Time**
- Wall-clock reads (`Date.now()`, `now()`), timezones, DST transitions, month/year boundaries.
- Timeouts racing real work; a fixed `sleep(100)` that's usually enough.
- Token/cert/session expiry mid-run. Clock skew between machines.
- Tests that break at midnight, on the 29th–31st, or in a non-UTC TZ. Try `TZ=Pacific/Kiritimati`.

**Order**
- Test order (many runners randomize; `--random-order-seed`, `-p no:randomly`, `--shard`).
- Map/dict/set iteration order, `Object.keys` ordering, hash seeds (`PYTHONHASHSEED`).
- Unstable sorts on equal keys; DB rows returned without `ORDER BY` (order is *not* guaranteed).
- Module import/init order, decorator/registration side effects.
- Filesystem listing order (`readdir` is unordered; differs between macOS and Linux).

**Concurrency**
- Read-modify-write without a lock; check-then-act (TOCTOU).
- Two requests hitting the same row; missing unique constraint or transaction.
- Shared mutable module-level state, singletons, connection pools reused across tests.
- Async work not awaited — the classic: the assertion runs before the update lands.
- Signals, cancellation, cleanup racing the operation it's cleaning up after.
- Reach for the tools: `go test -race`, TSAN (`-fsanitize=thread`), `pytest-xdist` isolation,
  Java's `jcstress`.

**State leakage**
- Previous test's DB rows, files, env vars, global config, mocks not restored, fake timers not
  reset, `localStorage`, cookies, service workers, in-memory caches.
- Rule: each test creates what it needs and destroys what it made. If tests pass alone but
  fail together, this is the bucket — bisect the test *order* to find the polluter, then fix
  the polluter, not the victim.

**Environment**
- OS (macOS is case-insensitive, Linux is not; path separators; line endings).
- Locale/encoding (`LC_ALL`, UTF-8 vs. latin-1, `toLowerCase` in Turkish).
- Versions: runtime, compiler, dependency minor bumps from an unpinned range, transitive dupes.
- Resource limits: memory (OOM-killer leaves *no* app-level error — check `dmesg`/exit 137),
  file descriptors, disk, CPU count changing parallelism.
- Network: DNS, proxies, IPv6 vs. IPv4, egress firewalls, flaky third-party endpoints, retries.
- CI-only: no TTY, no display, different arch (arm64 vs. x86-64), shallow clone, no git history,
  secrets absent, containers with a different clock or entropy.

**Data**
- Empty collections, single-element, exactly-at-limit, unicode/emoji/RTL, nulls, duplicates,
  very large values, floats (`0.1 + 0.2`), integer overflow, timezone-naive datetimes.
- Records created by an older schema version; nullable columns filled in later.
- Randomness: uuid/hash collisions in a shortened prefix, random test fixtures, sampling.

---

## Step 3: make it deterministic

Force the hidden variable to a fixed value, and confirm the failure rate goes to 0% or 100%.
That confirmation *is* the diagnosis.

- Freeze time (`jest.useFakeTimers`, `freezegun`, `sinon`, injectable clock).
- Fix seeds (`PYTHONHASHSEED=0`, seeded RNG, fixed test order).
- Pin the environment (exact versions, `TZ=UTC`, `LC_ALL=C`) — then unpin one at a time to
  find which one mattered.
- Serialize concurrency (`-p 1`, `--maxWorkers=1`, single connection) to confirm it's a race.
- **Widen the race window** to make an intermittent bug reliable: add a `sleep` inside the
  suspected critical section, throttle the CPU, add network latency, run under a sanitizer or
  heavy load. A 1% bug at 100% is easy to fix.

Then invert: once fixed, remove the determinism aid and re-run the loop 100× to prove it.

---

## "Works on my machine" / CI-only

Treat as differential debugging (`techniques.md` §4) with a fixed procedure:

1. Get the **full** CI log, plus the runner image and versions. Read the setup steps, not just
   the failure.
2. Reproduce CI locally: run the exact same command in the same container image
   (`docker run -it <ci-image> bash`), with the same env vars and the same flags. Most
   "unreproducible" CI bugs die here.
3. If it still passes locally, add diagnostics to the CI job: `env | sort`, versions, `ls -la`,
   `df -h`, `nproc`, the config the app actually loaded. Compare against local.
4. Common CI-only causes: shallow clone (`fetch-depth: 0` needed), missing secrets, cache
   restored from a stale key, parallelism, no TTY/color, artifacts from a previous job,
   `NODE_ENV=production` skipping devDependencies, timezone, arch, network restrictions.

---

## "It disappears when I add logging"

Real signal, not a curse. Adding a log changes timing, allocation, or optimization. It means:

- **A race** — the log slowed one side enough to lose it. Widen the window instead of narrowing it.
- **Uninitialized memory / UB** (C/C++/unsafe) — run ASan/UBSan/Valgrind before anything else.
- **The logged expression has a side effect**, or forces evaluation of something lazy.
- **Compiler/JIT optimization differences** — check the release-vs-debug behavior explicitly.

Use lower-perturbation observation: a debugger logpoint, a ring buffer written at the end,
`perf`/dtrace probes, or logging to memory instead of I/O.

---

## Production-only

- Get the request/trace/correlation ID from the report and follow it across every service.
- Compare the failing request against a successful one from the same minute.
- Check scale-related causes that never appear locally: pagination limits, connection pool
  exhaustion, rate limits, cold starts, multi-instance state assumptions (in-memory cache or
  sticky session assumed but not guaranteed), read replica lag, timeouts under real latency.
- Overlay the timeline with deploys, migrations, config/flag flips, cert rotations, and
  upstream provider incidents. "It started at 14:03" plus a deploy at 14:01 is a near-certain
  answer.
- Capture the exact failing payload (redacted) and replay it locally — that converts the
  problem into an ordinary reproducible bug, which is the goal of this entire section.
