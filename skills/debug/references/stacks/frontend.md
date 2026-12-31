# Frontend / browser / UI

React, Vue, Svelte, Angular, vanilla, SSR/SSG frameworks. The recurring theme: the DOM, your
state, and the network are three separate truths — find out which one is lying before editing
components.

---

## First moves

1. **Open the console.** Read every error and warning, including the ones you've been ignoring
   for months. React key/hydration warnings in particular are usually the actual bug.
2. **Network tab** — did the request fire? Status? **Look at the raw response body**, not the
   parsed preview. Check request headers (auth, content-type), CORS, redirects, and whether the
   response is cached (`disable cache`, `?cachebust=1`).
3. **Elements panel** — is the element in the DOM at all? Present but invisible? Check computed
   styles, not the stylesheet you *think* applies.
4. **Component devtools** (React/Vue/Svelte) — inspect the actual props and state at the moment
   of failure. Nine times out of ten the state is not what you assumed.
5. **Hard reload / incognito** — rules out stale bundles, service workers, and extensions in
   one step. Extensions injecting scripts cause a surprising share of "impossible" bugs.

---

## Symptom → likely cause

| Symptom | Look at |
|---|---|
| Nothing renders, blank page | JS error before mount; check console + whether the bundle 404'd |
| UI doesn't update after a change | State mutated in place instead of replaced; stale closure; missing key; unsubscribed store |
| Updates once then stops | Stale closure over old state in a callback/effect; missing dependency |
| Renders old data briefly, then correct | Cache/optimistic update, or a race between two fetches (out-of-order responses) |
| Renders correct, then wrong | A second effect/fetch overwriting; two sources of truth |
| Infinite render loop | Effect sets state it also depends on; new object/array/function identity each render |
| Click handler doesn't fire | Element covered by an overlay (`pointer-events`), listener attached before element exists, `stopPropagation` upstream, event delegation on a re-created node |
| Works on desktop, breaks on mobile | Viewport units, touch vs. click, iOS Safari quirks, `100vh`, hover-only affordances |
| "Hydration mismatch" / flash of wrong content | Server and client rendered different HTML: `Date`/random/locale/`window` used during render, or client-only state assumed on server |
| Styles not applying | Specificity, load order, CSS modules hash, Tailwind purge/content globs, shadow DOM boundary, `!important` upstream |
| Layout broken only sometimes | Content-dependent: long strings, missing images, async-loaded fonts, scrollbar width |
| Memory grows / tab gets slow | Listeners and subscriptions never removed on unmount; intervals not cleared; growing arrays in a store |
| Works dev, breaks prod build | Minification, tree-shaking, `NODE_ENV`, env vars not inlined, source-map-only assumptions, StrictMode double-invoke masking |

---

## State bugs — the dominant category

- **Where is the truth?** List every place the value lives: server, cache (React Query/SWR/
  Apollo), global store, component state, URL, `localStorage`, form library. Bugs live in
  the disagreements between them.
- **Mutation vs. replacement**: `arr.push(x); setState(arr)` doesn't re-render — same
  reference. Same for `obj.field = v`. Look for `sort()`, `reverse()`, `splice()` on props.
- **Stale closures**: a callback created in render captures that render's variables. If it's
  invoked later (timer, subscription, event listener), it sees old values. Use a ref, a
  functional update (`setX(prev => ...)`), or fix the dependency array.
- **Effect dependencies**: missing dep = stale data; unstable dep (object/array/function
  literal) = runs every render. Read what the linter says instead of silencing it.
- **Async races**: two in-flight requests, the slower one resolves last and wins. Fix with an
  abort controller or by ignoring results from stale requests (`if (id !== latestId) return`).
- **Keys in lists**: index-as-key with reordering/insertion causes state to attach to the wrong
  row. Symptom: "the wrong item is selected/checked/animating."

---

## Rendering and lifecycle

- Confirm whether the component even re-rendered (log in the body, or use the profiler) before
  debugging why the DOM is wrong.
- React 18 StrictMode double-invokes effects in dev — that *exposes* missing cleanup, it
  doesn't cause it. Fix the cleanup.
- SSR/SSG: know which environment each line runs in. `window`/`document` during render, or a
  value that differs between server and client (time, random, `Math`, locale, cookies), causes
  hydration mismatch. Guard with an effect or a client-only boundary.
- Suspense/lazy: a missing boundary or a promise recreated each render causes loops.

---

## Network layer

- Reproduce the request with `curl -v` outside the app. If curl works and the app doesn't, the
  bug is in your client code, headers, or auth — not the API.
- CORS failures are on the **server's** response headers; the browser message is generic on
  purpose. Check the preflight `OPTIONS` response separately.
- 401/403 on some requests only: token expiry mid-session, missing `credentials: 'include'`,
  cookie `SameSite`/`Secure`/domain, or a race where the request fires before auth resolves.
- Check the response is what you think: `content-type`, an HTML error page parsed as JSON,
  gzip, a trailing BOM, `204` with no body.

---

## CSS / layout

Binary-search the styles: delete half the rules (or half the DOM subtree) in DevTools and
watch. Then check, in order: specificity and source order, the box model (`box-sizing`),
stacking context (`z-index` is scoped by `transform`/`opacity`/`filter` ancestors), overflow
and flex/grid `min-width: auto` (the classic cause of "my flex child won't shrink"), and
whether a parent has `position`/`contain`/`overflow` that changes the rules for descendants.

---

## Tools worth using

- **Browser DevTools**: conditional breakpoints, XHR/fetch breakpoints, DOM mutation
  breakpoints ("break on subtree modification" — finds who is changing the DOM), event listener
  breakpoints, Performance panel, "Rendering → paint flashing" for re-render hunting.
- **Framework devtools** for state/props/render timing.
- **Playwright/Cypress traces** for e2e failures — a trace with DOM snapshots per step tells
  you exactly which step diverged. `npx playwright show-trace trace.zip`.
- `document.querySelectorAll(sel).length` in the console to confirm a selector matches before
  you blame the code that uses it.
