# CLIs, scripts, and scheduled jobs

Command-line tools, shell scripts, build tooling, cron/systemd jobs. The recurring theme:
**the process's environment is not your shell's environment**, and the failure is usually in
that gap.

---

## First moves

1. **Read the exit code**: `echo $?`. `0` success · `1` general · `2` misuse/usage · `126` not
   executable · `127` command not found · `130` Ctrl-C · `137` SIGKILL (**usually the OOM
   killer** — check `dmesg`) · `139` segfault · `143` SIGTERM.
2. **Run with verbosity**: `-v`, `-vvv`, `--debug`, `--dry-run`. For shell scripts,
   `bash -x script.sh` (or `set -x`) prints every expanded command — this alone solves most
   shell bugs, because it shows what the command *became* after expansion.
3. **Separate the streams**: `cmd >out.txt 2>err.txt`. Errors hidden in a pipeline are common.
4. **`which -a cmd` / `type -a cmd`** — you may be running a different binary than you think
   (a shim, an alias, an older version earlier in `PATH`, a shell function).

---

## Environment differences

The bug is almost always here when "it works when I run it manually."

- **Non-interactive shells don't read your rc files.** `~/.zshrc` / `~/.bashrc` are skipped for
  cron, systemd, CI, and `ssh host cmd`. Anything installed by nvm, pyenv, rbenv, conda,
  Homebrew shellenv, or a `PATH` export in your rc **will not exist**. Use absolute paths, or
  source the environment explicitly in the job.
- Cron: minimal `PATH` (often `/usr/bin:/bin`), no `DISPLAY`, different `HOME`, `%` is special
  in crontab (escape it), and the working directory is `$HOME`. Redirect output to a log —
  otherwise it goes to mail you'll never read.
- systemd: check `journalctl -u <unit> -n 100`; `Environment=`/`EnvironmentFile=`,
  `WorkingDirectory=`, and the user the unit runs as.
- Docker/CI: different user (often root, or a non-root with no `$HOME` write access), different
  locale, no TTY (`isatty` false changes color/prompt/progress behavior), read-only filesystem.
- Compare directly: run `env | sort` in both contexts and `diff` the output. This finds it fast.

---

## Symptom → likely cause

| Symptom | Look at |
|---|---|
| `command not found` in a script but not the terminal | `PATH` differs; alias/function only in the rc file; use absolute paths |
| `permission denied` | Executable bit (`chmod +x`), the shebang line, mount options (`noexec`), file ownership, SELinux |
| Shebang errors / weird syntax errors | CRLF line endings (`file script.sh`, `dos2unix`), `#!/bin/sh` vs. `#!/bin/bash` (bashisms in sh), `env` not in `/usr/bin` |
| Works with a file, breaks with another | Spaces or globs in filenames — quote every variable: `"$var"`, `"$@"` |
| Pipeline "succeeds" despite failure | Only the last command's status counts — use `set -euo pipefail` |
| Reads config in one context, not another | Relative paths resolved against the **CWD**, not the script location. Resolve with `$(cd "$(dirname "$0")" && pwd)` |
| Hangs forever | Waiting on stdin (add `< /dev/null`), waiting on a lock, or a prompt with no TTY |
| Output looks fine interactively, garbled when piped | Colors/progress bars/TTY detection; buffering (`stdbuf -oL`, `PYTHONUNBUFFERED=1`) |
| Works for you, fails for another user | `$HOME`-relative config, permissions, umask, group membership, a cached credential |
| Fails only on macOS or only on Linux | BSD vs. GNU tools (`sed -i`, `date`, `readlink`, `grep -P`), case-insensitive filesystem |
| Argument parsed wrong | Flag ordering, `--` separator, values starting with `-`, quoting eaten by an intermediate shell |

---

## Shell script hygiene while debugging

```bash
set -euo pipefail        # exit on error, undefined var, and failed pipe stage
set -x                   # trace (or run: bash -x script.sh)
trap 'echo "FAILED at line $LINENO: $BASH_COMMAND" >&2' ERR
```

Beware: `set -e` does not fire inside `if`/`&&`/`||` conditions or command substitutions in
subshells the way people expect. When behavior is confusing, check the status explicitly.

Quote everything. Unquoted `$var` word-splits and glob-expands — the cause of an enormous share
of "it broke on that one filename" bugs.

---

## Packaged / distributed CLIs

- **Test the installed artifact**, not `node ./src/cli.js` — `npm i -g`, `pipx install`, the
  built binary. Bugs in `bin` entries, shebangs, permissions, and missing runtime files only
  appear there.
- Missing at runtime but present in dev: files excluded from the package (`files`,
  `MANIFEST.in`, embed directives), assets resolved relative to CWD instead of the executable,
  dev dependencies used in production code paths.
- Version confusion: `which -a`, and print the version at startup in debug mode. Users very
  often run an old globally-installed copy.
- Signal handling: does Ctrl-C clean up temp files and child processes? Orphaned children are a
  common "why is this port still in use" bug.
- Interactive prompts must degrade when `!isatty` — otherwise the tool hangs in CI.

---

## Scheduled and long-running jobs

- Log a start line, a heartbeat, and an end line with the exit status. Silence is
  indistinguishable from "never ran."
- Overlapping runs: a job that takes longer than its interval will run concurrently with itself.
  Use a lock file (`flock`) — the symptom is duplicated work or corrupted output.
- Missed runs: machine asleep/rebooted, DST shifting a fixed local hour (run in UTC), timezone
  differences between your machine and the server.
- Long jobs: check for OOM (exit 137), disk filling, connection/credential expiry mid-run, and
  no-progress hangs. Ship a stack dump on `SIGQUIT` if you can.
