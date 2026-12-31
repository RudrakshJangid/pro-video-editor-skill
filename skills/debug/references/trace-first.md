# Trace-first instrumentation

Instrument **every checkpoint along the path from entry to symptom in one pass**, predict what
each should print, run once, and read the first divergence.

This is the default localization strategy whenever you can re-run the failing code. It usually
resolves a bug in one or two passes.

---

## Why this beats step-by-step bisection here

Classic binary search minimizes the *number of probes*. That's the right optimization when
probing is cheap — a debugger, a REPL, a human sitting at the keyboard.

For a coding agent the scarce resource is the **round trip**: each probe means an edit, a run,
and a human pasting output back. Eight probes is eight round trips and eight chances to lose
the thread.

| | Bisection | Trace-first |
|---|---|---|
| Round trips | ~log₂(n) | **1** (2 if you need to zoom in) |
| Tokens per trip | small | large |
| Evidence produced | one bit per probe | the whole execution history |
| Ruled out afterwards | half the path | **everything before the divergence, proven** |
| Fails when | probes are expensive | you can't re-run, or logging perturbs the bug |

The trace also kills the agent's worst habit. Given a trace, "the value is wrong at CP11 and
right at CP10" is an observation. Without one, "it's probably the null check" is a guess in the
same shape as an observation.

---

## The protocol

### Step 0 — map the path before writing any log

List the checkpoints from entry to symptom. Do this first, as an explicit list. Include:

- the entry point (request, click, CLI invocation, event, test start)
- every **boundary crossing**: function/module/service/process/thread hop, network call, DB
  query, queue publish/consume, serialization, cache read/write
- every **branch** — and log which way it went *plus the operands that decided it*
- every **transform** of the value in question — log it **before and after**
- every `await` / async hop
- every `catch`, early return, and guard clause (bugs hide in the paths nobody logs)
- the exit / the point where the symptom is observed

If you're unsure the path is right, show the list to the user before instrumenting. Correcting
it now costs one message; discovering it after a run costs a full cycle.

### Step 1 — predict each checkpoint

**This is the step that makes it one-shot.** Write down what you expect *before* you see the
output:

| CP | Location | Logging | Expected |
|---|---|---|---|
| CP03 | `auth.ts:41 verifyToken entry` | `token.len`, `alg`, `exp` | len ~800, alg `RS256`, exp in the future |
| CP04 | `auth.ts:58 after jwt.verify` | `claims.sub`, `claims.aud` | sub = the user id, aud = `api.example.com` |
| CP05 | `auth.ts:63 branch` | `aud === expected`, both operands | `true` |

Then the diagnosis is mechanical: **the first checkpoint where actual ≠ expected is where the
bug lives.** Everything before it is proven innocent — record that in the ledger's `RULED OUT`.

If you can't state an expectation for a checkpoint, you don't understand that step yet. That is
worth knowing before you run anything.

### Step 2 — instrument

Rules, in priority order:

1. **Sequential IDs so gaps are visible.** `[dbg:auth-500 CP07]`. If the output goes
   `CP05, CP06, CP09`, execution never reached CP07 — the divergence is between CP06 and CP07
   and you found it without reading a single value. This is the highest-value trick here.
2. **One grep tag per investigation** — `[dbg:<short-slug>]`. Makes removal verifiable (Step 5).
3. **Values with their types and shapes**, never bare presence. `undefined` vs `"undefined"` vs
   `null` vs `""` vs `0` vs `NaN` vs `[]` print alike and behave nothing alike. Log
   `typeof`/`repr`, `length`/`len`, and `Object.keys` for objects.
4. **Both operands of every decisive condition**, plus the result and the branch taken.
   `a === b` returning false is only informative next to what `a` and `b` were.
5. **Entry *and* exit** of each function, including the throw path. "Entered but never returned"
   is a diagnosis that a single log line cannot give you.
6. **A correlation id** (request/job/user/trace id) on every line, so concurrent flows can be
   separated in the output. Without it, interleaved async logs are unreadable.
7. **Millisecond timestamps** when anything is timing-, ordering-, or performance-related.
8. **Flush / unbuffer** near crashes (`flush=True`, `PYTHONUNBUFFERED=1`, `stdbuf -oL`) — the
   most important line is the one that dies in the buffer.
9. Write to **stderr** when stdout is data (CLIs, pipes).

```js
const T = (cp, msg, data) =>
  console.error(`[dbg:auth-500 CP${cp}] ${new Date().toISOString()} rid=${rid} ${msg}`,
    JSON.stringify(data));

T('07', 'aud check', { actual: claims.aud, expected: cfg.aud,
                       equal: claims.aud === cfg.aud, type: typeof claims.aud });
```

```python
def T(cp, msg, **kv):
    print(f"[dbg:auth-500 CP{cp}] rid={rid} {msg} " +
          " ".join(f"{k}={v!r}({type(v).__name__})" for k, v in kv.items()),
          file=sys.stderr, flush=True)

T("07", "aud check", actual=claims.get("aud"), expected=cfg.aud)
```

**Volume control** — a flooded trace is as useless as no trace:

- Inside loops: log the first 3 iterations, the last one, and the total count. Or log only on a
  condition (`if (item.id === suspectId)`, `if (v is None)`).
- Truncate large payloads: log `len`, the shape/keys, and the first ~200 chars — not the whole
  10KB body.
- Hot paths: gate everything behind an env var (`if (process.env.DBG)`) so one run is
  instrumented and normal runs aren't.

**Redaction** — you are about to paste this into a chat. Never log passwords, tokens, API keys,
cookies, auth headers, PII, or full payment/health records. Log their *shape* instead:
`token.len=812 token.prefix=eyJhbGciOi… valid=true`. That answers every question you actually
have about a credential.

### Step 3 — stop, hand over, and wait

Output for the user:

- the **exact command** to run
- the checkpoint→expectation table from Step 1
- what to paste back: **all** lines matching `[dbg:<slug>]`, plus the error/stack, plus anything
  that looks unrelated

Then **stop.** Do not propose a fix, do not "meanwhile also try…", do not edit logic while
waiting. Instrumenting and then guessing anyway discards the entire point of the technique.

*(If you can run the code yourself — you have shell/test access — run it, then continue straight
to Step 4. The discipline is identical; you just skip the handoff.)*

### Step 4 — read the trace, in this order

1. **Gaps.** Which checkpoint IDs never printed? Execution stopped or diverged between the last
   one that printed and the first that didn't. Check that *before* reading any values.
2. **First divergence from prediction.** Walk the trace against your table. Stop at the first
   mismatch — later mismatches are usually downstream consequences, not separate bugs.
3. **Structurally wrong values**: `undefined`/`null`/`NaN`/`""`/`[]`/`{}`, a string where a
   number belongs, `length: 0`, a wrong type, a truncated id, a stringified object.
4. **Branches taken that shouldn't have been** — especially a `catch` that logged and a guard
   clause that returned early. Trace the operands that sent it there.
5. **Ordering and timing**: interleaved correlation ids where you assumed sequential execution,
   a gap of seconds where you expected milliseconds, an exit logged before its entry, a
   duplicate CP sequence (the path ran twice).

Then write the finding as an observation, with the line as evidence:

> `[observed]` CP10 prints `claims.aud="api.example.com "` (len 17, trailing space) while CP10's
> expected is `"api.example.com"` (len 16) → the `===` at CP11 is false → 401. CP01–CP09 match
> predictions and are ruled out.

### Step 5 — zoom in, or fix

- **Divergence pinned to a specific line** → you're done localizing. Go to phase 4 (Explain) of
  `SKILL.md` — the causal chain still has to be written, and the fix still has to go at the
  root, not at the checkpoint where you noticed it.
- **Divergence between two distant checkpoints** → **second pass**: dense instrumentation of
  *only* that span, every statement if it's short. This is the "second shot," and it's where
  the technique earns its keep. Remove the first pass's now-irrelevant logs to keep the output
  readable.
- **Trace matches every prediction and the bug still happened** → a genuinely useful result:
  your model of the path is wrong. The code taking that path is not the code you instrumented
  (wrong file, wrong build, stale bundle, a second code path, a proxy/cache in front), or the
  symptom originates outside the path you mapped. Run the assumption audit in `SKILL.md`.

### Step 6 — remove, verifiably

The cost of this technique is a large number of log lines. Pay it back:

```bash
rg -n '\[dbg:auth-500\]'     # must return nothing before you call the fix done
git diff                     # then read every remaining line
```

Also revert the helper function, the env-var gate, any `flush`/buffering changes, imports added
for logging, and any timeout you loosened to make the trace readable. A single tag per
investigation is what makes this a one-command check instead of an archaeology dig.

---

## When *not* to trace-first

| Situation | Do this instead |
|---|---|
| Can't re-run (one-shot prod event, user's machine) | Mine existing logs/telemetry; add instrumentation and ship it, then wait for a recurrence (`techniques.md` §8) |
| **Logging makes the bug disappear** | It's a race or memory bug. Widen the window instead of narrowing it — `heisenbugs.md` |
| Path is unknown or enormous | One **coarse** pass first (8–12 checkpoints at module boundaries) to find the segment, then a dense pass inside it |
| Hot loop / high-throughput | Conditional logging, sampling, or a debugger with a conditional breakpoint |
| A debugger is available and the repro is fast | A breakpoint gives you *every* local at once, not just the values you thought to log — `instrumentation.md` |
| "It worked last week" | `git bisect run` is strictly cheaper — the machine finds the commit while you do nothing |

---

## Anti-patterns

- `console.log('here')` — proves a line ran, the least useful available fact.
- Logging only after a transform. You need before **and** after to know which side is wrong.
- Instrumenting only the happy path. The `catch`, the early return, and the default branch are
  where the bug is hiding, precisely because nobody logs them.
- 400 lines from a loop, burying the four that mattered.
- No correlation id on concurrent work — the trace becomes unreadable interleaving.
- Predicting nothing, then reading the output and finding something that "looks suspicious."
  That's how you fix the wrong thing with high confidence.
- Instrumenting and guessing at a fix in the same message.
- Leaving the logs in — or removing "most" of them.
