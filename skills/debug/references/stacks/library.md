# Libraries, packages, and SDKs

Code other people consume. The defining difficulty: **the bug report comes from an environment
you can't see**, and half of all reports are integration or version problems rather than
defects in your logic.

---

## First move: separate "our bug" from "their setup"

Build the smallest possible reproduction **outside** your repo — a fresh directory, install the
published package, run the failing snippet:

```bash
mkdir /tmp/repro && cd /tmp/repro && npm init -y
npm i your-lib@1.4.2      # the exact version reported
node index.mjs            # minimal snippet from the report
```

Fails → it's your bug, and you now have a clean repro. Passes → the difference is in their
environment, and your next job is to find it (versions, bundler, config, module format, another
package). Both outcomes are progress; skipping this step means debugging in the dark.

Test against the **published artifact**, not your source. `npm pack` / `pip wheel` /
`go build` the real thing — a huge class of library bugs exists only in what actually ships.

---

## The packaging layer — check this before your logic

| Symptom | Cause to check |
|---|---|
| `Cannot find module` / bad import path | `exports` map missing a subpath, `main`/`module`/`types` pointing at a file that isn't published, `files` in package.json excluding `dist` |
| Works in CJS, breaks in ESM (or vice versa) | Dual-package hazard, missing `type` field, `require` of an ESM-only dep, `__dirname` in ESM, default-export interop (`.default.default`) |
| Types not found / `any` | `types` path wrong, missing `.d.ts` in the tarball, `moduleResolution: bundler|node16` mismatch, missing peer dep types |
| Works in Node, breaks in the browser/edge | Node built-ins (`fs`, `path`, `crypto`) imported at top level, `process.env` reads, no `browser`/`edge` condition in `exports` |
| Breaks only in the consumer's bundler | Tree-shaking (missing `sideEffects`), minification of a name you rely on, `import.meta` handling, transitive CJS/ESM |
| "It works when I link it locally" | `npm link` resolves deps differently and can duplicate the framework — reproduce via `npm pack` instead |
| Two versions of your lib in one app | Duplicate install (check `npm ls <pkg>`), breaks singletons, `instanceof`, and React context |

**Always run `npm ls <pkg>` / `pip show` / `go list -m all` in the consumer project.** Duplicate
or unexpected versions explain a large fraction of "impossible" library bugs.

---

## Version and compatibility

- Confirm the version they're actually running (`node -p "require('your-lib/package.json').version"`)
  — not the one they say. Lockfiles, caches, and monorepo hoisting lie.
- Diff their peer dependency versions against your supported range. An unpinned transitive minor
  bump is a common trigger for "it broke and we changed nothing."
- Check your own changelog between their last-good and current version, and check upstream
  changelogs of your dependencies.
- Reproduce across the support matrix: Node/Python versions, TS versions, bundlers (Vite,
  webpack, Rollup, esbuild), runtimes (Node, Deno, Bun, workers), and both module formats. Set
  the CI matrix to whatever range you claim to support — claiming a range you never test is the
  underlying bug.

---

## API misuse vs. defect

If the report is "it doesn't work," reconstruct exactly how they called it before assuming a
defect. Frequent causes:

- Not awaiting an async API; calling before an `init`/`ready` step resolves.
- Mutating an object you handed out (or you mutating one they handed in — libraries should not
  mutate inputs).
- Sharing an instance across requests/threads when it isn't safe, or creating a new one per
  call when it's meant to be a singleton.
- Relying on behavior you never documented — which is now effectively part of your API.
- Missing cleanup (`close`, `dispose`, `unsubscribe`) causing leaks they attribute to you.

Even when it *is* misuse, ask whether the API invited it. If several users make the same
mistake, the fix belongs in the library: a clearer error, a runtime assertion, a stricter type,
or a better default. "It's documented" is rarely the right resolution.

---

## Debugging when you can't see their environment

Ask for, or add support for, evidence:

- Minimal reproduction repo (link a template; make it the first thing your issue template asks
  for). This alone resolves most reports.
- `your-lib doctor` / debug output: your version, runtime version, OS, relevant config, and
  resolved dependency versions.
- A `DEBUG=your-lib:*` (or equivalent) verbose mode that logs decisions at the boundaries —
  what config was loaded, what request was sent, what fallback was taken.
- Error messages that carry context and a next step: what was expected, what was received,
  which input caused it, and a doc link. A library error that reads `Invalid argument` costs
  every consumer an hour.

---

## Before releasing the fix

- Add the consumer-level regression test — ideally an install-and-run test against the packed
  artifact, not just a unit test against source.
- Check the fix in **both** module formats and every runtime you claim to support.
- Is this a behavior change for existing users? Even a bug fix can be a breaking change if
  people worked around the bug. Semver accordingly and note it in the changelog.
- Verify the published tarball contents (`npm pack --dry-run`, `tar tzf`) — the classic
  release-day bug is a fix that never shipped because `dist/` wasn't in `files`.
