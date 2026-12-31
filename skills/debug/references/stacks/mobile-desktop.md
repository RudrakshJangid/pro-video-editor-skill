# Mobile and desktop apps

iOS, Android, React Native, Flutter, Electron, Tauri, native desktop. The defining
difficulties: **you don't control the environment**, the OS can suspend or kill you at any
time, and the failing build is often one you can't attach a debugger to.

---

## First moves

1. **Get the real logs from the real device**, not the simulator:
   - Android: `adb logcat -v time` (filter with `--pid=$(adb shell pidof -s <pkg>)`)
   - iOS: Console.app with the device attached; `xcrun simctl spawn booted log stream`
   - Electron: main-process logs go to stdout, renderer logs to its own DevTools — check both
   - Crash reports: Xcode Organizer, Play Console → Crashes & ANRs, Sentry/Crashlytics
2. **Symbolicate the crash.** An unsymbolicated stack is unreadable; make sure dSYMs /
   ProGuard-R8 mapping files / source maps are uploaded for every release build.
3. **Establish the matrix**: OS version, device model, app version, build type (debug vs.
   release), locale, and whether it's a fresh install or an upgrade. Bugs here are nearly
   always confined to a slice of that matrix — find the slice first.

---

## Symptom → likely cause

| Symptom | Look at |
|---|---|
| Only in release builds | Optimization/minification, ProGuard stripping a class used by reflection or JSON deserialization, `assert` removed, different signing/permissions, disabled logging hiding the real error |
| Only on upgrade, not fresh install | Migration of stored data/DB schema, stale cached files, old keychain/prefs values, a changed serialization format |
| Only on fresh install | An initialization step you never test because your device already has the state |
| Crash on launch for some users | Missing permission declaration, unsupported OS version API, corrupted cached state, locale-specific parsing |
| Works foreground, breaks in background | OS suspension, background execution limits, Doze/App Standby, killed socket, revoked location access |
| Data lost | Writes not flushed before termination — persist on lifecycle callbacks, not on exit |
| UI freezes / ANR | Work on the main thread: I/O, JSON parsing, image decode, synchronous network. Take a thread dump at the freeze |
| Memory warnings / OOM | Full-resolution images, leaked contexts/activities, retain cycles (iOS: strong self in closures), unbounded caches |
| Works on wifi, fails on cellular | Timeouts, IPv6-only networks, captive portals, ATS/cleartext-traffic policy, larger latency exposing races |
| Layout broken on one device | Notch/safe area, small or very large screens, font scaling/accessibility sizes, RTL, split-screen, foldables |
| Permission-related failure | Runtime permission denied or revoked while backgrounded; "ask every time"; permanently denied requires sending the user to Settings |

---

## Lifecycle is the recurring theme

The OS may pause, background, low-memory-kill, or rotate/recreate your app at any moment.
Reproduce these deliberately — most lifecycle bugs never appear during normal manual testing:

- Android: enable **"Don't keep activities"** in developer options; rotate the device; use
  `adb shell am kill <pkg>` to simulate a background kill, then relaunch from the recents list.
- iOS: background the app, then terminate from Xcode and relaunch via the icon; test state
  restoration; simulate a memory warning in the simulator.
- Verify: does state survive? Are callbacks fired against a destroyed view? Are subscriptions
  cleaned up? "Fragment not attached", "view already released", and use-after-free crashes all
  come from this.

---

## Cross-platform frameworks

**React Native / Flutter**

- Determine which side the bug is on before digging: JS/Dart, the bridge, or native. A native
  crash log with no JS frames means native or bridge.
- Metro/bundler cache is a real source of ghosts: `--reset-cache`, clean build, delete
  derived data / `.gradle` caches when behavior contradicts the code.
- Debug vs. release JS engine differences (Hermes vs. JSC, dev-mode checks); dev-only
  behaviors like remote debugging changing timing.
- Native modules: version mismatches with the RN/Flutter version, missing pod install /
  gradle sync, autolinking failures. Symptom: "undefined is not an object (native module)".

**Electron / Tauri**

- Two processes: main (Node) and renderer (Chromium). Know where your code runs — most
  confusion is `require`/`fs` unavailable in the renderer with context isolation on, or
  `window` unavailable in main.
- IPC: log both sides; check channel names and that the handler is registered before the send.
- Packaged app differs from `npm start`: asar packaging changes paths (`__dirname` inside
  asar), native modules need rebuilding for Electron's ABI (`electron-rebuild`), and
  code-signing/notarization/entitlements can block file, network, or camera access silently.
- Paths: use `app.getPath(...)`, never a path relative to CWD.

---

## Getting evidence from devices you don't own

- Remote logging/crash reporting with breadcrumbs — the sequence of screens and actions before
  the crash is usually more diagnostic than the stack.
- A hidden in-app diagnostics screen (versions, flags, last errors, device info) that users can
  screenshot pays for itself immediately.
- Ask for: exact steps, OS version, device, app version, and whether it happens after a fresh
  install. Then reproduce on that exact configuration — a device farm or an old simulator
  image is worth the setup.
- Feature-flag risky changes so you can turn a bug off for affected users while you fix it —
  mobile release cycles are too slow to rely on a hotfix.
