"""Detached, single-user polling with atomic local reports."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import webbrowser

from fazmetrics import roots, scan


def save(path, text):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False,
                                     encoding="utf-8") as stream:
        stream.write(text)
    try:
        os.replace(stream.name, path)
    finally:
        Path(stream.name).unlink(missing_ok=True)


def acquire(home):
    # The OS releases the byte lock even if the worker exits unexpectedly.
    handle = (home / "worker.lock").open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def running(home):
    handle = acquire(home)
    if handle is None:
        return True
    handle.close()
    return False


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def publish(home, report, samples, interval, error=False):
    template = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    data = json.dumps(dict(report=report, samples=samples, interval=interval,
                           error=error)).replace("<", r"\u003c")
    save(home / "dashboard.html", template.replace("/*REPORT*/null", data))


def worker(home, folders, interval, snapshot):
    lock = acquire(home)
    if lock is None:
        return 1
    with lock:
        stop = home / "stop"
        stop.unlink(missing_ok=True)
        key = json.dumps([folders, snapshot]).encode()
        archive = home / (hashlib.sha256(key).hexdigest() + ".json")
        samples = json.loads(archive.read_text()) if archive.exists() else []
        report = None
        state = home / "status"
        save(state, "Scanning")
        try:
            while not stop.exists():
                try:
                    current = scan(folders, snapshot)
                    if stop.exists():
                        break
                    stamp = now()
                    samples = (samples + [dict(time=stamp, **current["totals"])])[-2000:]
                    save(archive, json.dumps(samples))
                    publish(home, current, samples, interval)
                    report = current
                    save(state, f"Last scan {stamp} | interval {interval}s")
                except (OSError, ValueError):
                    if report:
                        publish(home, report, samples, interval, error=True)
                    save(state, f"Scan failed at {now()}. Check folders and Git. Retrying.")
                deadline = time.monotonic() + interval
                while not stop.exists() and time.monotonic() < deadline:
                    time.sleep(0.25)
        finally:
            if report:
                publish(home, report, samples, 0)
            save(state, "Stopped")
            stop.unlink(missing_ok=True)
    return 0


def launch(home, folders, interval, snapshot):
    if running(home):
        raise ValueError("Tracking is already running. Use --stop before changing folders.")
    opts = (dict(creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
            if os.name == "nt" else dict(start_new_session=True))
    state = home / "status"
    state.unlink(missing_ok=True)
    child = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), str(home), str(interval),
         str(int(snapshot)), *folders], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, cwd=home, **opts)
    for _ in range(100):
        if child.poll() is not None:
            raise ValueError("Tracker failed to start. Check local storage and permissions.")
        if state.exists() and running(home):
            print(f"Tracking every {interval}s. Use --dashboard to view or --stop to end.")
            return
        time.sleep(0.05)
    raise ValueError("Startup unconfirmed. Check --status.")


def manage(args):
    home = Path(os.environ.get("FAZMETRICS_HOME", "~/.fazmetrics")).expanduser().resolve()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    page = home / "dashboard.html"
    if args.status:
        print("Running | " + (home / "status").read_text() if running(home) else "Stopped")
    elif args.stop:
        if running(home):
            (home / "stop").touch()
            for _ in range(40):
                if not running(home):
                    break
                time.sleep(0.1)
        print("Stopping after current scan" if running(home) else "Stopped")
    elif args.track:
        launch(home, [str(p) for p in roots(args.folders)], args.interval, args.snapshot)
    else:
        if args.folders:
            with_lock = acquire(home)
            if with_lock is None:
                raise ValueError("Tracking is active. Use --dashboard without folders.")
            with with_lock:
                report = scan(args.folders, args.snapshot)
                publish(home, report, [dict(time=now(), **report["totals"])], 0)
        if running(home) and not (home / "status").read_text().startswith("Last scan"):
            raise ValueError("No current report yet. Use --status for scan progress.")
        if not page.exists():
            raise ValueError("No report yet. Wait for the first scan or supply folders.")
        print(page.as_uri())
        if not args.no_open:
            webbrowser.open(page.as_uri())


if __name__ == "__main__":
    raise SystemExit(worker(Path(sys.argv[1]), sys.argv[4:], int(sys.argv[2]), bool(int(sys.argv[3]))))
