# Instrumentation

Getting information out of a running system without fooling yourself — and cleaning up after.

> **Placing logs to localize a bug?** Read `trace-first.md` instead — it covers the full-path,
> one-pass protocol (map → predict → instrument → run → read the first divergence), which is the
> default way to use everything below. This file is the reference for the individual tools:
> what makes a log line useful, debuggers, stack dumps, tracing, profiling, and cleanup.

---

## Logging that actually pays off

A `console.log("here")` tells you a line executed. That is the least useful fact available.
Log **identity + values + timing**, and make your lines greppable.

```js
console.log('[dbg:auth] verifyToken exp=%s now=%s skew=%dms userId=%s',
  claims.exp, now, now - claims.exp * 1000, claims.sub);
```

```python
print(f"[dbg:etl] row={i} keys={sorted(row)} nulls={[k for k,v in row.items() if v is None]}", flush=True)
```

Rules:

- **Unique tag** (`[dbg:...]`) on every temporary line — trivially greppable, trivially
  removable, obviously not production logging.
- **Log the value AND its type/shape.** `undefined` vs. `"undefined"` vs. `null` vs. `""` vs.
  `0` vs. `NaN` all print similarly in some languages and behave nothing alike. Use
  `JSON.stringify(x)`, `typeof x`, `repr(x)`, `%#v`, `dput()`.
- **Log both sides of a comparison** that's behaving oddly, plus the result. `a === b` failing
  is only informative next to what `a` and `b` actually were.
- **Include a correlation id** (request id, user id, job id, trace id) so you can follow one
  flow through interleaved concurrent output.
- **Flush / disable buffering** for crash-adjacent logs (`flush=True`, `process.stderr.write`,
  unbuffered `stdbuf -o0`) — otherwise the most important line dies in the buffer.
- **Log entry AND exit** of the suspect function, including the return value and the exception
  path. "It entered but never returned" is a huge clue that a single log line hides.
- **Timestamps with milliseconds** when anything is timing-related.
- Prefer `stderr` when `stdout` is data (CLIs, pipes) — otherwise you corrupt the output you're
  debugging.

Structured logs already in the app? Raise the level temporarily (`LOG_LEVEL=debug`,
`DEBUG=app:*`, `RUST_LOG=trace`, `--verbose`, `-vvv`) before writing your own — someone already
instrumented this path.

**Canary check:** if your new log doesn't appear, do not assume the code didn't run. First
prove your log *can* appear (throw an exception there deliberately). Silent logs usually mean
a stale build, a filtered log level, the wrong process, or a different file than you think.

---

## Debuggers — worth it more often than agents assume

A breakpoint shows you the *whole* frame — every local, the call stack, the actual types —
instead of the three values you thought to print. Non-interactive contexts can still use them
via one-shot scripted sessions.

| Stack | Entry point |
|---|---|
| Node/TS | `node --inspect-brk ./script.js` + `chrome://inspect`; `debugger;` statement; VS Code attach |
| Browser | DevTools → Sources → breakpoint; `debugger;`; **conditional** and **DOM/XHR/event** breakpoints |
| Python | `breakpoint()` (PEP 553); `python -m pdb -c continue script.py`; `pytest --pdb` drops in at the failure |
| Go | `dlv test ./pkg -- -test.run TestX`; `dlv attach <pid>` |
| Rust | `rust-lldb`/`rust-gdb`; `RUST_BACKTRACE=full` |
| Java/Kotlin | `-agentlib:jdwp=transport=dt_socket,server=y,suspend=y,address=5005` |
| Ruby | `binding.irb` / `debug` gem |
| C/C++ | `gdb --args ./bin arg`, `lldb -- ./bin`; `bt full`, `watch -l expr` |
| PHP | Xdebug + `xdebug_break()` |

High-value features people forget:

- **Conditional breakpoints** — `i === 4173 && item.id === 'abc'`. Essential inside loops.
- **Logpoints** — print without pausing and without editing code (Chrome, VS Code).
- **Watchpoints / data breakpoints** — break when a *value* changes. The direct answer to
  "who is mutating this?" (`watch` in gdb/lldb, "break on property change" in DevTools).
- **Break on exception (including caught)** — finds the exception that something swallows.
- **Attach to a running process** — for hangs and for "only fails in the real environment."

---

## Getting a stack out of a stuck process

For hangs, deadlocks, and infinite loops, the stack of the *stuck* process is the answer.

```bash
# Java
jstack <pid>                      # look for BLOCKED threads and who holds the monitor
# Python
py-spy dump --pid <pid>           # no code change, works on prod
# Go
kill -QUIT <pid>                  # full goroutine dump to stderr; or /debug/pprof/goroutine?debug=2
# Node
kill -USR1 <pid>                  # opens the inspector; then connect and pause
# Native
gdb -p <pid> -batch -ex 'thread apply all bt'
# Anything, macOS
sample <pid> 5                    # 5-second sampling profile
```

Read it for: which thread/goroutine is where, what lock it waits on, and who holds that lock.

---

## Tracing the boundaries

When you suspect the problem is *outside* your process:

| Question | Tool |
|---|---|
| What syscalls / files / sockets? | `strace -f -e trace=file,network -p <pid>` (Linux), `dtruss`/`fs_usage` (macOS) |
| What HTTP is actually sent? | mitmproxy, Charles, `HTTP_PROXY`, browser Network tab (check **raw** headers/body) |
| Are packets even leaving? | `tcpdump -i any -A 'port 443'`, `nc -vz host port`, `dig`, `curl -v --trace-time` |
| What SQL actually ran? | DB query log, `EXPLAIN ANALYZE`, ORM echo (`echo=True`, `logging: true`) |
| What env does the process see? | `cat /proc/<pid>/environ | tr '\0' '\n'`, `ps eww <pid>` |
| Which file is it really opening? | `lsof -p <pid>`, `strace -e trace=openat` |
| Is it the container or the code? | run the same command inside the container by hand |

`curl -v` (or `--trace-ascii -`) beats guessing about headers, redirects, TLS, and auth every
single time.

---

## Performance and memory

**Never optimize before measuring.** The bottleneck is essentially never where it feels like.

- Profilers: Chrome Performance panel, `node --prof` / `clinic`, `py-spy top`, `cProfile`,
  `pprof` (Go), `perf`/`flamegraph`, Instruments (macOS), `async-profiler` (JVM).
- Flame graphs first (where is wall time), then targeted timers.
- Time only the suspect region; whole-run timings hide everything.
- Memory: heap snapshot at T1 and T2, **diff them**, sort by retained size, and inspect the
  retainer path. Usual suspects: caches without eviction, event listeners never removed,
  closures over big objects, unbounded queues, global registries, unclosed connections.
- N+1 queries and accidental O(n²) inside a loop account for a large share of "it got slow
  when we got users."

---

## Cleanup checklist — do not skip

Before you call the fix done, remove or revert:

- [ ] All `[dbg:...]` logs, `console.log`, `print`, `dd()`, `debugger;`, `breakpoint()`
- [ ] Commented-out code you left "just in case"
- [ ] Hardcoded values, stubbed returns, mocked responses, disabled auth
- [ ] Loosened timeouts/retries, `sleep()` calls added to "fix" timing
- [ ] `.only` / `.skip` / `xit` / `@pytest.mark.skip` on tests
- [ ] Verbose log levels, extra dependencies, scratch files and repro scripts
- [ ] Temporary env vars or config edits (check `.env`, CI config, `docker-compose`)

Then **read your own diff** (`git diff`) line by line. Every line should be explainable as part
of the fix or its test. If you can't explain a line, delete it.
