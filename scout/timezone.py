"""Share of a project's human commits made in the +05:30 time zone.

Only commit metadata is downloaded (no files), and only project-level totals are kept: no names, no emails.
"""
import re
import shutil
import subprocess
import tempfile
from collections import Counter

BOT = re.compile(r"\[bot\]|dependabot|renovate|github-actions|-bot\b|\bbot@", re.I)
IST = "+0530"


def parse(log, until=None):
    """log lines: '<YYYY-MM-DD>|<zone>|<author>'. Returns a Counter of zones."""
    zones = Counter()
    for line in log.splitlines():
        day, _, rest = line.partition("|")
        zone, _, author = rest.partition("|")
        if BOT.search(author) or (until and day > until):
            continue
        zones[zone] += 1
    return zones


def commit_log(repo, timeout=90):
    d = tempfile.mkdtemp(prefix="scout-")
    try:
        subprocess.run(["git", "clone", "-q", "--bare", "--filter=tree:0", "--single-branch",
                        f"https://github.com/{repo}", d + "/r"], check=True, timeout=timeout,
                       capture_output=True, env={"GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin",
                                                 **{k: v for k, v in __import__("os").environ.items()}})
        return subprocess.run(["git", "-C", d + "/r", "log", "--date=format:%Y-%m-%d|%z", "--format=%ad|%an <%ae>"],
                              capture_output=True, text=True, errors="replace", timeout=timeout).stdout
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)


def ist_share(repo, until=None):
    log = commit_log(repo)
    if log is None:
        return None
    z = parse(log, until)
    n = sum(z.values())
    return {"commits": n, "ist": z[IST], "share": round(z[IST] / n, 3) if n else 0.0}
