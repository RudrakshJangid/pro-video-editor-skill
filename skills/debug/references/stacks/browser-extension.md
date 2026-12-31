# Browser extensions (Chrome / Firefox / Edge)

Extensions are several isolated programs pretending to be one. Nearly every extension bug is
"the wrong context" or "the message never arrived."

---

## Know your contexts — each has its own console

| Context | Can access | Console location |
|---|---|---|
| Service worker (MV3) / background page (MV2) | most `chrome.*` APIs; **no DOM, no `window`** | `chrome://extensions` → "service worker" link |
| Content script | the page's DOM; **isolated JS world**; limited `chrome.*` | the page's own DevTools console (select the extension context in the dropdown) |
| Popup / options / side panel | full `chrome.*`, own DOM; **destroyed when closed** | right-click the popup → Inspect |
| Injected page script (`world: MAIN`) | the page's real JS globals; **no `chrome.*`** | page console |
| Offscreen document | DOM APIs for the worker | `chrome://extensions` |

**The single most common mistake:** expecting a content script to see the page's JavaScript
variables. It cannot — isolated worlds share the DOM, not the JS heap. To reach page globals
you must inject into `MAIN` world and communicate via `window.postMessage` or DOM events.

Second most common: debugging in the wrong console and concluding the code didn't run.

---

## MV3 service worker lifecycle — the biggest source of MV2→MV3 bugs

The service worker **terminates after ~30 seconds of inactivity** and restarts on the next
event. Consequences:

- **Global variables do not persist.** Any state in a module-level variable is gone. Use
  `chrome.storage.local` / `session`. Symptom: "it works, then stops working after a while."
- **Listeners must be registered synchronously at the top level** of the worker script. A
  listener registered inside an `async` callback, a `setTimeout`, or after an `await` won't
  exist when the worker restarts to handle that very event.
- `setTimeout`/`setInterval` do not survive termination — use `chrome.alarms` (minimum ~30s).
- Long async work can be killed mid-flight. Keep operations short or re-entrant.
- No `XMLHttpRequest`, no DOM, no `localStorage` in the worker. Use `fetch` and
  `chrome.storage`; use an offscreen document if you genuinely need DOM APIs.
- Check `chrome://extensions` → Errors, and whether the worker shows "inactive" — click it to
  wake it and watch the log.

---

## Messaging

Message bugs dominate. Debug by logging **both** the send and the receive with a shared id — a
message that vanishes silently is the norm, not the exception.

- `sendResponse` used asynchronously requires `return true` from the listener; without it the
  channel closes and the caller's callback never fires (or gets `undefined`).
- "Receiving end does not exist": no listener in the target context — the content script isn't
  injected in that tab (check `matches`, and note that content scripts are **not**
  retroactively injected into tabs open before install/reload), the popup is closed, or the
  worker is starting up.
- Content script → worker: `chrome.runtime.sendMessage`. Worker → content script:
  `chrome.tabs.sendMessage(tabId, ...)` — you need the right `tabId`.
- Messages are structured-cloned: no functions, no DOM nodes, no class instances with methods.
- For streams/long-lived exchanges use `chrome.runtime.connect` ports, and handle
  `port.onDisconnect` (which fires when the worker sleeps).

---

## Symptom → likely cause

| Symptom | Look at |
|---|---|
| Content script doesn't run | `matches` pattern, `run_at` timing, page is a `chrome://`/webstore URL (always blocked), the tab predates installation, iframe vs. top frame (`all_frames`) |
| Works on first load, not after navigation | SPA client-side routing doesn't re-inject content scripts — listen for `history` changes or use `chrome.webNavigation` |
| `chrome.X is undefined` | Wrong context (page script or content script), or missing permission in the manifest |
| Permission errors | Missing `permissions`/`host_permissions`; MV3 `activeTab` only grants access after a user gesture; optional permissions not yet requested |
| Fetch blocked in content script | Page CSP applies to the page's world; do network calls from the service worker instead |
| Styles leak into or out of the page | Your CSS applies to the page's DOM — scope it hard or use shadow DOM / closed roots |
| Popup state resets | The popup is destroyed on close — persist to `chrome.storage` |
| Storage writes lost | Async API not awaited; quota exceeded (`chrome.storage.sync` has small per-item and total quotas); worker killed mid-write |
| Works unpacked, breaks when packed | Missing `web_accessible_resources`, missing files in the zip, CSP differences, remote code (forbidden in MV3) |
| Firefox differs | `browser.*` promise API vs. `chrome.*` callbacks (use `webextension-polyfill`), background page vs. worker, manifest differences |

---

## Practical workflow

1. Reload the extension after **every** change to the worker or manifest
   (`chrome://extensions` → reload). Content script changes also need the *page* reloaded.
2. Keep three consoles open: worker, page (with the content-script context selected), popup.
3. `chrome://extensions` → Errors is the first place to look for silent failures.
4. Test the packed build (`Pack extension`, or load the zip) before release — permissions, CSP,
   and file inclusion behave differently.
5. Check the manifest against what you think it says; a typo in `matches` fails silently.
6. For store rejections/behavior differences, test in a **fresh profile** with no other
   extensions — extension-vs-extension conflicts are real and hard to see otherwise.
