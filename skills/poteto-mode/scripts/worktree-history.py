"""Read only workspace metadata. No transcript text is printed or matched."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import time


def files_for(host, root):
    home = Path.home()
    if host == "claude-code":
        base = Path(os.environ.get("CLAUDE_CONFIG_DIR", home / ".claude")) / "projects"
        slug = str(root).replace("/", "-").replace(".", "-")
        yield from (base / slug).glob("*.jsonl")
        yield from (base / slug).glob("*/subagents/*.jsonl")
    elif host == "pi":
        base = Path(os.environ.get("PI_CODING_AGENT_DIR", home / ".pi/agent")) / "sessions"
        slug = str(root).lstrip("/").replace("/", "-").replace(":", "-")
        yield from (base / f"--{slug}--").glob("*.jsonl")
    elif host == "codex":
        base = Path(os.environ.get("CODEX_HOME", home / ".codex")) / "sessions"
        yield from base.glob("*/*/*/rollout-*.jsonl")


def workspaces(path, host, roots):
    with path.open(encoding="utf-8") as stream:
        for index, line in enumerate(stream):
            record = json.loads(line)
            if host == "pi":
                if record.get("type") == "session":
                    yield record.get("cwd")
                return
            if host == "codex":
                if index == 0:
                    if record.get("type") != "session_meta":
                        return
                    cwd = record.get("payload", {}).get("cwd")
                    if not isinstance(cwd, str) or not any(Path(cwd).is_relative_to(root) for root in roots):
                        return
                    yield cwd
                elif record.get("type") == "turn_context":
                    yield record.get("payload", {}).get("cwd")
            elif record.get("cwd"):
                yield record["cwd"]


def history(host, roots):
    dates = {}
    pinned = set()

    def record(cwd, stamp, pin=False):
        if not isinstance(cwd, str) or not os.path.isabs(cwd):
            return
        path = Path(os.path.normpath(cwd))
        for root in roots:
            if path == root or root in path.parents:
                dates[root] = max(dates.get(root, 0), stamp)
                if pin:
                    pinned.add(root)
                break

    if host == "hermes":
        home = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
        db = home / "state.db"
        if db.is_file():
            with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as conn:
                for root in roots:
                    prefix = str(root) + "/"
                    rows = conn.execute(
                        "SELECT cwd, coalesce(last_activity_at, ended_at, started_at), pinned "
                        "FROM sessions WHERE cwd = ? OR substr(cwd,1,?) = ?",
                        (str(root), len(prefix), prefix))
                    for cwd, stamp, pin in rows:
                        record(cwd, float(stamp or 0), pin)
    else:
        for host_name in (("codex", "pi") if host == "agents" else (host,)):
            # Codex keeps a single dated store. The other hosts use per-workspace directories.
            for root in roots[:1] if host_name == "codex" else roots:
                for path in files_for(host_name, root):
                    if path.is_symlink():
                        continue
                    try:
                        stamp = path.stat().st_mtime
                        for cwd in workspaces(path, host_name, roots):
                            record(cwd, stamp)
                    except (OSError, ValueError, UnicodeError, AttributeError):
                        continue
    return dates, pinned


def main():
    host, *paths = sys.argv[1:]
    roots = sorted(map(Path, paths), key=lambda path: len(path.parts), reverse=True)
    dates, pinned = history(host, roots)
    for root in roots:
        stamp = dates.get(root)
        day = time.strftime("%Y-%m-%d", time.localtime(stamp)) if stamp else "unknown"
        state = "pinned" if root in pinned else "recent" if stamp and time.time() - stamp <= 4 * 86400 else "review"
        print(f"{day}\t{state}\t{root}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, sqlite3.Error, ValueError, OverflowError) as error:
        sys.exit(f"Session metadata unavailable ({type(error).__name__})")
