# FazMetrics

See how much source is in a workspace today and how its Git activity has changed
by month. FazMetrics includes a CLI, an offline browser dashboard and optional background scans. Reports contain anonymous project
numbers, language names and counts. No account, web service or Python packages
are needed.

## Run it

Install Python 3.12+ and a recent Git (2.45+ recommended) on your PATH.
Download or clone this repository and open a terminal in the extracted folder.
For CLI scans alone, you can copy just `fazmetrics.py` to a tools directory.

~~~sh
# Linux
python3 fazmetrics.py ../app ../tools
python3 fazmetrics.py --snapshot ../app
python3 fazmetrics.py --format json ../app > report.json
python3 fazmetrics.py --format csv ../app > report.csv
~~~

~~~powershell
# Windows PowerShell
py -3 fazmetrics.py "..\My App" ..\tools
py -3 fazmetrics.py --format json "..\My App" | Set-Content -Encoding utf8 report.json
~~~

For direct scans, supply at least one folder. Use `--help` to see options. A missing folder or
Git error exits with status 2. Check the exit status before consuming stdout.
For a quick inventory of large workspaces use `--snapshot`. Git still reads
ignore rules, but history is disabled and its numeric fields stay zero.

## Dashboard and automatic tracking

Keep `fazmetrics.py`, `tracking.py` and `dashboard.html` together.
Start with a one-time dashboard, or start the tracker and open its report.

~~~sh
# Preview one scan in your default browser
python3 fazmetrics.py --dashboard ../app ../tools

# Start automatic scans, then open the dashboard after the first scan
python3 fazmetrics.py --track ../app ../tools --interval 300
python3 fazmetrics.py --status
python3 fazmetrics.py --dashboard

# Stop automatic scans and keep the last report
python3 fazmetrics.py --stop
~~~

On Windows use `py -3` in place of `python3`. Use `--dashboard --no-open`
to print the local file URL without launching a browser.

The report works offline in a modern browser with JavaScript enabled.
Inspect the last 120 snapshots with the slider, switch to up to 36 active
Git months, sort projects, or export the current report as JSON. Samples and
active months are spaced evenly. Snapshot charts scale from the visible
minimum to maximum. The change under nonblank lines uses the oldest retained
sample. Git charts start at zero and disappear when there is no Git activity.

**What runs in the background?** A detached process scans the selected roots,
waits 300 seconds by default after each scan, then repeats. You can close the
terminal and browser. The page reloads every 10–60 seconds while tracking.
Use `--status` to check the worker, especially after sleep or a crash.
Use `--stop` before changing folders, upgrading, or removing the tool.
A scan in progress can take time to finish. Restart tracking manually after
logout or reboot. No startup service is installed.

Each scan reads saved files and, by default, Git history. Use
`--track --snapshot` for cheaper scans without history, or lengthen the
interval for large trees. Edits between scans may be missed. FazMetrics
doesn't measure time spent coding or record keystrokes. A failed scan leaves
the previous counts intact and retries after the interval.

**Local storage.** One tracker and one latest dashboard share
`~/.fazmetrics` by default. A one-off dashboard replaces the latest page.
Up to 2,000 timestamped totals are retained per folder set and snapshot mode.
Starting again with the same selection resumes that history. To isolate
workspaces, set `FAZMETRICS_HOME` to a separate private directory outside
your repositories and use it for all commands. To clear saved data, stop
the tracker and remove the dedicated state directory. Reports contain counts
and timestamps. The folder arguments may be visible in local process lists.

## Reading a report

A synthetic example with one tracked Python file and an untracked Go file
could start like this.

~~~text
FazMetrics  /  1 project
Current    5 nonblank lines in 2 files
Git HEAD   1 commit   +4 / -0
~~~

The four added lines could include a blank line. The two untracked lines count
only in the current snapshot. Bars scale to the largest line count in each
section or to the busiest month by commits.

* **Projects** include each selected folder and each nested standalone Git
  checkout. A workspace containing repositories can have a zero-file row of
  its own. Overlapping selections collapse into the outermost folder, including
  its exclusions. A selected subfolder without its own .git is a plain folder.
  Parent history and parent ignore files are outside that scope. Separate
  clones count separately.
* **Current** includes tracked, modified and untracked regular UTF-8 source
  files. Each non-whitespace line counts once, including comments. Empty files
  count as files. Language comes from the extension table in fazmetrics.py.
* **History** covers all locally reachable commits from HEAD, including merges
  and changes to excluded files in the commit count. Months use the committer's
  local calendar date. Missing months have no commits. Git numstat records
  additions and deletions including blanks, edits and reversions. Merge diffs
  are omitted. Git detects renames by similarity and the destination name
  determines inclusion. A pure detected rename adds no lines. Shallow clones
  have partial history. Churn cannot tell you how many lines anyone ever wrote.
* **Filters** apply current Git ignore rules even to tracked paths. Plain
  folders use a temporary Git directory for ignore matching. Hidden entries,
  common dependency and build folders, config and secret filename patterns,
  generated suffixes and minified bundles are skipped. Snapshot checks also
  reject NUL bytes, invalid UTF-8 and common generation notices in the first
  five lines. History uses Git's binary detection and path filters only.
  Heuristics can miss custom layouts or exclude handwritten code. Use
  .gitignore to refine the selection.

### Integrations

JSON includes `version`, `history_enabled`, `totals`, `projects`, `languages`
and `activity`. Read `totals.lines` for a current counter or
`activity["2025-02"].commits` for a monthly chart. CSV contains the same
metrics in rows grouped by scope and label. Blank cells mean inapplicable.
Sum one scope at a time to avoid double counting. Project labels such as P01
are assigned in scan order and may change when selections change.

## Privacy and limits

No telemetry, source uploads or remote API calls. Direct scans write reports to
stdout without paths, source, authors, commit messages or hashes. Counts and
dates may still be identifying. Review exports before sharing them.

Use trusted, stationary local working trees with ordinary Git metadata.
Directory and file links are skipped, linked roots and .git pointer files
(including linked worktrees and many submodules) are rejected. The scanner
does not sandbox Git or protect against concurrent path swaps or hostile
repository configuration. Keep Git updated. History is processed in memory.
See [security guidance](SECURITY.md) and [contributing](CONTRIBUTING.md).

MIT licensed. Python and Git are separate runtime prerequisites. No third-party
libraries are bundled.
