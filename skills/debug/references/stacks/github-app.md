# GitHub apps, bots, webhooks, and CI

Integrations that run on someone else's events, with someone else's tokens, under someone
else's permissions. Debug them by answering three questions in order: **did the event arrive,
was I authorized, and did my code handle it?**

---

## 1. Did the event arrive?

- **GitHub App settings → Advanced → Recent Deliveries** (or repo → Settings → Webhooks →
  Recent Deliveries). This shows the exact payload, your response status, and body. It is the
  ground truth, and it has a **Redeliver** button — the best debugging tool in this stack,
  because it converts a one-shot event into a repeatable one.
- No delivery at all? The event type isn't subscribed in the app settings, the app isn't
  installed on that repo/org, or the action doesn't emit what you think (e.g. `push` doesn't
  fire for tag-only pushes with some settings; `pull_request` needs the right `action` types).
- Delivery with a 4xx/5xx from your side → your endpoint is reachable, so it's your handler.
- Delivery timing out → GitHub gives you ~10 seconds. **Acknowledge with 200 immediately and
  process asynchronously**; slow handlers cause retries and duplicate processing.
- Local development: `smee.io`, `gh webhook forward`, ngrok, or Cloudflare Tunnel. Save real
  payloads to fixture files and replay them with `curl` — that turns webhook debugging into
  normal local debugging.

---

## 2. Signature and auth

| Symptom | Cause |
|---|---|
| Signature verification fails | You're hashing the **parsed** body instead of the raw bytes — body parser middleware ordering. Also check the correct secret, and `sha256` vs. `sha1` |
| 401 from the API | Wrong token type for the call, or an expired one |
| 404 on a resource that exists | Almost always **permissions**, not existence — GitHub returns 404 rather than 403 to avoid leaking private resources |
| 403 with a rate-limit message | Secondary rate limits/abuse detection — add backoff and reduce concurrency |
| Works for one org, not another | The installation lacks that permission or repo; permission changes require the org admin to **accept** them |

Token model, which is where most confusion lives:

- **JWT** (signed with your app's private key, max 10 min) → only for app-level endpoints and
  for minting installation tokens.
- **Installation access token** (per installation, expires in 1 hour) → this is what you use
  for almost all repo API calls. Cache it, and refresh on expiry — a token cached longer than
  an hour is a classic intermittent 401.
- **User access token** (OAuth flow) → acting *as the user*; subject to that user's permissions.
- `GITHUB_TOKEN` in Actions → scoped to that repo and workflow run; its permissions are
  controlled by the `permissions:` block and by org/repo default settings. It also
  **deliberately does not trigger further workflow runs** — the reason "my bot's push doesn't
  start CI." Use a PAT or app token if you need that.

Check the private key format (`\n` escaping in env vars is a frequent breakage) and the clock —
JWTs fail if your server clock is skewed.

---

## 3. Event handling logic

- **Idempotency**: GitHub retries deliveries, and events can arrive more than once or out of
  order. Key off the delivery id (`X-GitHub-Delivery`) or a natural key so re-processing is
  harmless. Duplicate comments/labels/builds mean this is missing.
- **Filter by `action`**: `pull_request` fires for `opened`, `synchronize`, `edited`, `closed`,
  `labeled`… Handling all of them identically causes storms.
- **Ignore your own events** or you'll build an infinite loop (your comment triggers your
  handler, which comments again). Check the sender's `type == "Bot"` / your app's login.
- Payloads differ between event types and between fork and same-repo PRs (`head.repo` can be
  null; secrets and tokens are restricted for `pull_request` from forks — that's the usual cause
  of "works for team members, fails for outside contributors").
- Check the payload you actually received against the docs; log the raw body for failures.

---

## GitHub Actions / CI specifics

| Symptom | Look at |
|---|---|
| Workflow doesn't run | Wrong `on:` trigger, workflow not on the default branch (for some triggers), path/branch filters, workflow disabled after 60 days of repo inactivity, or the push came from `GITHUB_TOKEN` |
| Passes locally, fails in CI | Environment diff — see `heisenbugs.md`. Reproduce in the same container image |
| Missing git history / tags | Default checkout is shallow: `fetch-depth: 0` |
| Secrets are empty | Not available to fork PRs, wrong environment, name typo, or an org policy blocking them |
| Fails only on rerun / only first run | Cache key restored something stale — try "re-run without cache" |
| Permission denied writing to the repo | `permissions:` block missing `contents: write` / `pull-requests: write` |
| Job hangs | Waiting on stdin, a service container that never became healthy, or a prompt with no TTY |

Debugging tools: re-run with **debug logging** enabled (`ACTIONS_STEP_DEBUG=true` secret), add
a step that dumps `env | sort`, versions, `git log --oneline -5`, and `ls -la`; use
`act` or the same container locally; or add an SSH/tmate step for interactive access on a
failing run (remove it afterwards).

---

## Rate limits and scale

- Read the `x-ratelimit-remaining` / `x-ratelimit-reset` headers and log them; hitting the
  limit presents as sporadic failures for large installations only.
- Prefer conditional requests (`ETag` / `If-None-Match`) — 304s don't count against the limit.
- Use GraphQL to avoid N+1 REST calls when walking large trees.
- Back off on `retry-after`; retrying immediately makes secondary limits worse.
- Test against a repo/org with realistic scale — bugs here only appear above a few hundred
  items (pagination is the other one: **always paginate**, the default page size will silently
  truncate your results and produce "missing" data with no error).
