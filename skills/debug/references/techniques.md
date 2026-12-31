# Localization techniques

Ways to turn "somewhere in this system" into "this line, on this input." Pick by what you
have: a working comparison, a known-good past, a large input, or none of the above.

---

## 1. Binary search in the code path

The default move. Works with zero tooling.

1. Identify the path from entry (request, click, CLI invocation) to symptom.
2. Pick the **midpoint**. Print or breakpoint the relevant state there.
3. State correct at the midpoint → bug is downstream. Incorrect → upstream. Discard half.
4. Repeat.

Log the *values you care about plus their identity*, not `"here"`:

```js
console.log('[dbg:checkout] step=afterTax cartId=%s subtotal=%o tax=%o', cart.id, subtotal, tax);
```

20 candidate functions resolve in ~5 probes. Reading all 20 takes an hour and you'll skim the
one that matters.

**Also binary-search the config**: strip the config/feature flags/middleware to nothing, confirm
the bug disappears, then add half back. Same for a big CSS/build/tsconfig file.

---

## 2. Binary search in history — `git bisect`

When it worked before and doesn't now, the machine can find the commit for you.

```bash
git bisect start
git bisect bad                 # current commit is broken
git bisect good v1.4.0         # a commit/tag you know was fine
# git checks out a midpoint; test it; then:
git bisect good | git bisect bad
...
git bisect reset
```

**Automate it** — this is the real power, and it means you can bisect 500 commits over lunch:

```bash
git bisect start HEAD v1.4.0
git bisect run ./repro.sh      # exit 0 = good, non-zero = bad, 125 = skip this commit
```

`repro.sh` can be anything: a test invocation, a curl + grep, a build. Make it exit 125 when
the commit can't be evaluated (build broken, deps unavailable) so bisect skips it.

Tips:
- Reinstall deps inside the script if lockfiles change across the range.
- `git bisect skip` for commits that won't build.
- Merge-heavy history: `git bisect --first-parent` bisects only mainline commits.
- Bisect finds the commit that *exposed* the bug, which is not always the commit that
  *created* it. Read the diff before concluding.
- No history to bisect? Bisect **dependency versions** instead — pin the previous major/minor
  of the suspect package and retest.

---

## 3. Delta debugging — shrink the input

A 4,000-line failing input hides its cause. Minimize it mechanically:

1. Delete half the input. Still fails? Keep going with that half.
2. Doesn't fail? Restore, delete the other half.
3. Continue until removing *any single element* makes the failure disappear.

What's left is the minimal reproducer, and it is usually self-explanatory. Applies to
JSON payloads, CSV rows, HTML, SQL, config, a failing test file, a repro repo, and to
**code** — delete unrelated modules/components until only the failing skeleton remains.

Automate with `git stash`-style checkpoints, or tools: `creduce`/`cvise` (C/C++),
`shrinkray`/`hypothesis` (Python), `jsfuzz`-style shrinkers, or a 15-line bisect script over
lines of a file. Property-based test frameworks (Hypothesis, fast-check, QuickCheck) shrink
automatically — worth reaching for when the input space is large.

---

## 4. Differential debugging — compare working vs. broken

The fastest technique when you have both. The cause is always inside the diff.

| Axis | How to diff |
|---|---|
| Environment | `env`, versions (`node -v`, `python -V`, compiler, OS), locale, TZ, arch (arm64 vs x86) |
| Dependencies | lockfile diff, `npm ls <pkg>` / `pip freeze` / `go list -m all` — check for duplicate versions |
| Input | the failing payload vs. a passing one, byte-for-byte (`diff <(jq -S . a) <(jq -S . b)`) |
| Data | the broken user/tenant/record vs. a working one — nulls, unicode, empty arrays, permissions |
| Build | dev vs. prod bundle, minified vs. not, source maps, tree-shaking, `NODE_ENV` |
| Machine | your laptop vs. CI vs. prod — filesystem case sensitivity, file limits, memory, network egress |
| Time | last good release vs. now — deploys, migrations, config changes, cert/token expiry, upstream API changes |

Then **binary-search the diff**: apply half the differences to the working case, see which half
carries the failure. Ten differences resolve in three or four experiments.

Also compare *runs of the same thing*: capture verbose logs of a passing and a failing run,
`diff` them, and read the first place they diverge. That line is very close to your bug.

---

## 5. Trace backwards from the symptom

When forward reasoning is expensive, walk the causal chain in reverse.

1. Where is the wrong value **read**?
2. Where was it **written**? (`grep` the assignment, `git log -S '<value>'`, set a watchpoint,
   or a conditional breakpoint `if (val === undefined)`.)
3. Why did the writer produce it? Recurse.

Ask **"why is it null/wrong/missing"**, not "how do I stop the crash." The crash site is where
the bug surfaced; the write site is where it was born. Fix the second, not the first.

For "where did this value come from", the two highest-leverage tricks:
- Throw and print a stack trace at the moment of the bad write:
  `if (Number.isNaN(x)) console.trace('[dbg] NaN entering', {x, ctx})`
- Wrap or proxy the setter/property temporarily to log every mutation with a stack.

---

## 6. Subtractive debugging

Delete things until the bug disappears. Comment out middleware, plugins, event listeners,
components, CSS rules, `useEffect`s, decorators. The removal that fixes it is the neighborhood
of the cause. Especially good for "something in this 40-plugin config is doing it."

Inverse: start from a **blank minimal project** and add pieces until the bug appears. Slower,
but it produces a shareable reproducer — which is the required artifact for a dependency bug
report, and often solves it before you finish.

---

## 7. Make the invisible visible

- **Assert invariants** at each stage boundary (`assert total >= 0`, schema-validate between
  pipeline steps). The first failing assert localizes the corruption instantly.
- **Diff the state** — dump state before/after an operation to files and `diff` them. Far more
  reliable than eyeballing a nested object in a console.
- **Record and replay** — capture the exact request/event that fails and replay it locally on
  demand (saved `curl`, fixture file, HAR, recorded webhook payload). This converts an
  intermittent production bug into a deterministic local one, which is usually the whole game.

---

## 8. When there is no repro

Ordered by cost:

1. **Mine what you have** — logs, traces, error-tracker breadcrumbs, metrics around the
   timestamp, the user's exact steps, screenshots, the request ID.
2. **Correlate** — did it start with a deploy, migration, config change, dependency bump,
   traffic spike, cert rotation, or an upstream incident? Overlay timelines.
3. **Read the code for the reported path** and enumerate *every* way it could produce the
   symptom. Then rule each out with evidence, not with vibes.
4. **Add targeted instrumentation and ship it** — log the specific state that would
   discriminate between your top hypotheses, then wait for a recurrence.
5. **Force the conditions** — fault injection: kill a dependency, add latency, fill the disk,
   revoke a token, send the malformed payload, run at the tenant's data scale.

Say clearly which of these you're doing. "I could not reproduce; here is the instrumentation I
added and what to look for" is a legitimate, honest deliverable. A speculative fix presented as
a solution is not.
