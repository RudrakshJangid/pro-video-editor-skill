# Backend / API / services

HTTP servers, microservices, workers, and the databases behind them. The recurring theme:
**find the boundary where the request stopped being correct** — client → proxy → app →
middleware → handler → DB → downstream service.

---

## First moves

1. **Get the request ID / trace ID** from the failing request and follow it through every log
   and every service. Without correlation you're comparing unrelated events.
2. **Reproduce with `curl -v`** — exact URL, headers, body, method. Removes the client from the
   equation entirely, which is worth doing before anything else.
3. **Read the actual status code and body.** A 500 vs. 502 vs. 504 vs. 401 point to different
   layers: your code, the proxy/upstream, a timeout, and auth respectively.
4. **Check the layer boundaries** in order — did the request reach the load balancer? The app?
   The route handler? The DB? A canary log at each boundary answers this in one round trip.
5. **Overlay the timeline**: deploys, migrations, config/flag flips, cert rotation, dependency
   incidents. "It started at 14:03" is half a diagnosis.

---

## Symptom → likely cause

| Symptom | Look at |
|---|---|
| 404 on a route you wrote | Route not registered, wrong prefix/order, trailing slash, method mismatch, router mounted after a catch-all |
| 401/403 sometimes | Token expiry, clock skew between services, wrong audience/issuer, cookie domain/`SameSite`, per-tenant permission data |
| 500 with no useful message | Find the real exception — check swallowed errors, the error handler stringifying to `{}`, and logs upstream of the formatter |
| 502/504 | App crashed, isn't listening on the expected port/host (`0.0.0.0` vs `127.0.0.1`), or exceeded the proxy timeout |
| Request body empty / undefined | Missing body parser, wrong `content-type`, middleware ordering, body already consumed by another middleware |
| Works via curl, fails from the client | Headers, CORS preflight, `content-type`, cookies, HTTP version, or the client sending something different than you think |
| Intermittent timeouts under load | Connection pool exhaustion, N+1 queries, a lock, a missing index, thread/worker starvation |
| Memory grows until restart | Unbounded cache, leaked listeners/connections, request-scoped data on a module-level object |
| Works on one instance, not another | Instance-local state (in-memory cache, uploaded file on local disk, sticky-session assumption), config drift, partial deploy |
| Data is wrong but no error | Transaction boundaries, partial write, race between two writers, cache serving stale, missing `ORDER BY` |
| Fine locally, broken in prod | Env/config, network egress, IAM permissions, DB version, read replica lag, real latency and concurrency |

---

## Middleware and request lifecycle

Ordering is the most common structural bug. Log at each middleware entry with the request id
and confirm the order matches your intent. Watch for:

- Auth after the route it should protect; CORS after the handler; body parser after a
  middleware that reads the stream.
- Error-handling middleware registered before the routes (it will never fire).
- A middleware that returns early without calling `next()` — request hangs, no error.
- Async errors not propagated: an un-awaited promise inside a handler produces an
  unhandled rejection and a hung or 500 response with no stack near the cause.
- Global state set per-request on a shared object (leaks across concurrent requests, and it
  will look random).

---

## Database

- **Log the actual SQL** (ORM echo, DB log, `pg_stat_statements`) — the query you get is often
  not the query you wrote.
- `EXPLAIN ANALYZE` for slow queries. Sequential scan on a big table = missing index. Look for
  the row-count estimate being wildly off (stale statistics).
- **N+1**: one query in a loop over N results. Symptom: fine with test data, dies with real
  data. Count the queries per request; that number should not scale with result size.
- **Transactions**: is the write actually committed? Is the read inside the same transaction?
  Isolation level (a read committed transaction won't see a concurrent uncommitted write).
  Long transactions hold locks and cause timeouts elsewhere.
- **Connection pool**: exhausted pools present as timeouts, not as pool errors. Check for
  connections not released on the error path, and pool size vs. worker concurrency.
- **Migrations**: did it run? In what order? Does the code assume a column that exists only in
  some environments? Rolling deploys mean old and new code run against the same schema —
  every migration must be compatible with both.
- **Replica lag**: write to primary, read from replica, get stale data. Extremely common cause
  of "the record I just created doesn't exist."
- Check the data directly (`SELECT` it) before assuming the code is wrong. Nulls, duplicates,
  encoding, and timezone-naive timestamps in the actual rows explain a lot of "impossible" bugs.

---

## Caching

Ask, in order: **is the cache serving a stale value? Is the key wrong? Is it caching too
much?**

- Test with the cache disabled/bypassed. If the bug disappears, it's a cache bug — now find
  whether it's staleness, key collision, or missing invalidation.
- Key collisions across tenants/users/locales are a security bug as well as a correctness one.
  Check that every dimension that changes the value is in the key.
- Layers stack up: app memory → Redis → CDN → browser. Identify which layer served the stale
  copy (response headers, `age`, `x-cache`) before fixing.
- Thundering herd on expiry looks like a periodic latency spike.

---

## Async, queues, and background jobs

- Is the job enqueued, picked up, or completed? Log all three; the gap tells you the layer.
- Retries with side effects that aren't idempotent → duplicate emails/charges. Check for a
  dedupe key.
- Dead-letter queue: read it. The answer is often sitting there with a full stack trace.
- Poison messages block the queue; visibility timeouts shorter than processing time cause
  infinite reprocessing (symptom: the same job runs forever, several times over).
- Ordering is usually **not** guaranteed. If your code assumes it, that's the bug.

---

## Third-party and downstream

- Log the outbound request and the full response, including the status and body. Vendor errors
  are frequently 200-with-an-error-in-the-body.
- Check quotas, rate limits (`429`, `retry-after`), API version headers, deprecated endpoints,
  expired keys, IP allowlists, and status pages before rewriting your integration.
- Timeouts: yours must be shorter than the caller's, or you'll produce 504s upstream. Retries
  without backoff amplify an incident.

---

## Production incident checklist

1. Scope: how many users/tenants/endpoints? Is it total or partial?
2. Started when — correlate with the deploy/config/migration timeline.
3. **Mitigate first** if users are affected (roll back, flip the flag, scale up), *then*
   root-cause with the evidence you captured. Preserve logs/metrics before restarting anything.
4. Check dashboards: error rate, latency percentiles (p99, not mean), saturation (CPU, memory,
   pool, disk), and the same metrics for dependencies.
5. Capture one failing request end-to-end (headers, body, trace) so you can replay it locally.
6. Only after mitigation: reproduce locally with the captured payload and follow the normal
   six phases.
