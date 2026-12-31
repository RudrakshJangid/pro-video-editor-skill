# After the fix

The fix is the middle of the job, not the end. This phase is what stops the same bug coming
back next quarter with a different stack trace.

---

## 1. Prove it — the toggle test

Non-negotiable, takes 30 seconds:

```bash
git stash          # remove the fix
./repro.sh         # MUST fail
git stash pop      # restore the fix
./repro.sh         # MUST pass
```

If the bug doesn't come back when you remove the fix, you did not fix that bug. Something else
changed — a restart, a cache clear, a rebuilt artifact, a different input. Find out what,
because whatever it was is still broken.

---

## 2. Write the regression test

The test must **fail on the old code**. Verify that, don't assume it.

- Assert the *root-cause behavior*, not a coincidental side effect. If the bug was "config
  with a BOM parses to undefined", test `parseConfig` with a BOM — not the checkout page.
- Put it at the cheapest layer that genuinely catches the bug. A unit test that can't fail the
  way production failed is decoration; an integration test is the right call when the bug lives
  in the seam between components.
- Name it so a future reader knows what it protects:
  `parses config files with a UTF-8 BOM (regression: #1423)`.
- Add the minimized input from your delta-debugging as a fixture.
- Flaky/racy bug? Loop the test or force the interleaving deterministically. A test that
  catches a race 1% of the time is a future flake, not a guard.

If a regression test is genuinely impractical (needs prod data, a third-party outage, a rare
device), say so explicitly and add the next best thing: an assertion, an invariant check, a
log/alert that would catch a recurrence, or a documented manual check.

---

## 3. Find the siblings

Bugs of a kind travel in packs — the same author, the same pattern, the same misunderstood API.

```bash
rg -n 'JSON\.parse\(.*readFileSync'      # same unguarded pattern elsewhere
rg -n 'setTimeout\([^,]+\)'              # same missing-argument shape
git log -S 'parseConfig' --oneline       # who else touched this, and why
```

- Grep for the exact pattern that failed, across the whole repo.
- Check the other call sites of the function you fixed — did any depend on the buggy behavior?
- Check sibling code: if `parseConfig` had it, does `parseSecrets`?
- If the root cause was a misused API, the same misuse is likely everywhere it's used.

Fix the ones in scope; **list the rest** rather than silently expanding the change.

---

## 4. Assess the blast radius

Before you consider it shipped:

- Who/what else is affected by the *bug* (not the fix)? Bad data already written? Emails
  already sent? Wrong values cached, indexed, or propagated downstream?
- **Does bad data need repair?** A code fix that leaves corrupt rows behind fixes nothing for
  existing users. Say if a backfill or migration is needed.
- Does the fix change any behavior someone depends on — an API response shape, a default, an
  error message parsed by a client, a public type?
- Rollout risk: does it need a flag, a migration ordering, a coordinated deploy?
- Does it need a changelog entry, version bump, or a note to whoever reported it?

---

## 5. Close the loop — how did this ship?

Worth 60 seconds of honest thought, and worth surfacing to the user:

- **Why didn't a test catch it?** Missing case, wrong layer, or a test that asserted the bug?
- **Why was it hard to find?** Swallowed exception, useless error message, missing log,
  ambiguous naming, action-at-a-distance state? That's a real defect too — fixing it is often
  worth more than the bug fix.
- **Could the type system, a lint rule, a schema, or an assert have made it impossible?**
  Prefer making the bug *unrepresentable* over remembering not to write it again.
- **Was it a whole class of bug?** (Every `parseX` reads files unguarded; every handler forgets
  to await.) Then the fix is a shared helper or a lint rule, not fifteen patches.

---

## 6. Write it up

For a PR or handoff:

```markdown
### Symptom
<what the user saw, with the exact error and where>

### Root cause
<the causal chain: X → Y → Z → symptom, at file:line>

### Fix
<what changed and why it's at this layer, not a layer up or down>

### Verification
- Repro `<command>`: failed before, passes after (toggle test done)
- Regression test: `path/to/test.ts:42` — fails on the pre-fix commit
- Full suite / typecheck / lint: green

### Follow-ups
- <sibling occurrences found and not fixed here>
- <data repair needed / flag / migration>
- <the missing guardrail worth adding>
```

Keep the causal chain in the commit message too. In eighteen months, `git blame` on this line
will be the only documentation anyone has, and "fix bug" will not help them.
