#!/usr/bin/env python3
"""Watch coding agents' git worktrees and exit when one stops changing.

Run it in the background. It prints nothing while every worktree keeps changing, so
watching costs no model turns. When a worktree gives the same reading twice in a row
it prints one line per stalled worktree and exits with EXIT_STALLED. When every
worktree has been removed it exits with EXIT_ALL_REMOVED in silence.

A reading is the worktree's HEAD, the size of its uncommitted diff in lines, the time
of its newest edit among changed and untracked files, and whether a build process is
running inside it. Files git ignores, such as build output, are not read. A worktree
git cannot read twice in a row is reported the same way as a stalled one.

Build processes are found through /proc, so on a system without it none are seen.
"""

import argparse
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_INTERVAL_S = 300
DEFAULT_BUILD_PROCESS_NAMES = ("cargo", "rustc")
IDENTICAL_READINGS_FOR_STALL = 2
EXIT_ALL_REMOVED = 0
EXIT_STALLED = 3
SECONDS_PER_MINUTE = 60
SHORT_HASH_LENGTH = 7
NUMSTAT_BINARY_MARKER = "-"


@dataclass(frozen=True)
class Reading:
    head: str
    diff_line_count: int
    newest_edit_time_s: Optional[float]
    is_build_running: bool


@dataclass(frozen=True)
class Process:
    pid: int
    name: str


@dataclass(frozen=True)
class Stall:
    worktree: Path
    reading: Optional[Reading]


def git_output(worktree, *arguments):
    return subprocess.run(
        ["git", "-C", str(worktree), *arguments],
        capture_output=True,
        text=True,
        errors="surrogateescape",
        check=True,
    ).stdout


def diff_line_count(numstat):
    total = 0
    for line in numstat.splitlines():
        added, deleted, _path = line.split("\t", 2)
        if added != NUMSTAT_BINARY_MARKER:
            total += int(added) + int(deleted)
    return total


def edit_time_s(path):
    """None for a path that cannot be read. Git lists a deleted file as modified."""
    try:
        return os.lstat(path).st_mtime
    except OSError:
        return None


def newest_edit_time_s(worktree):
    listing = git_output(
        worktree, "ls-files", "-z", "--modified", "--others", "--exclude-standard"
    )
    edit_times_s = [
        edit_time_s(worktree / relative_path)
        for relative_path in listing.split("\0")
        if relative_path
    ]
    return max((time_s for time_s in edit_times_s if time_s is not None), default=None)


def parse_process_listing(listing):
    processes = []
    for line in listing.splitlines():
        pid, _, name = line.strip().partition(" ")
        if pid.isdigit():
            processes.append(Process(int(pid), os.path.basename(name.strip())))
    return processes


def running_processes():
    try:
        listing = subprocess.run(
            ["ps", "-eo", "pid=,comm="], capture_output=True, text=True, check=True
        ).stdout
    except (subprocess.CalledProcessError, OSError):
        return []
    return parse_process_listing(listing)


def is_process_inside(process, worktree):
    """A process whose working directory cannot be read counts as outside."""
    try:
        working_directory = Path(os.readlink(f"/proc/{process.pid}/cwd"))
    except OSError:
        return False
    return working_directory.is_relative_to(worktree.resolve())


def is_build_running(worktree, processes, build_process_names):
    return any(
        process.name in build_process_names and is_process_inside(process, worktree)
        for process in processes
    )


def worktree_reading(worktree, processes, build_process_names):
    """None when git cannot read the worktree."""
    try:
        return Reading(
            head=git_output(worktree, "rev-parse", "HEAD").strip(),
            diff_line_count=diff_line_count(
                git_output(worktree, "diff", "HEAD", "--numstat")
            ),
            newest_edit_time_s=newest_edit_time_s(worktree),
            is_build_running=is_build_running(worktree, processes, build_process_names),
        )
    except (subprocess.CalledProcessError, OSError):
        return None


class IdenticalReadingCounter:
    """Counts how many readings in a row each worktree has given unchanged."""

    def __init__(self):
        self._last_reading_and_count = {}

    def count_reading(self, worktree, reading):
        last = self._last_reading_and_count.get(worktree)
        count = last[1] + 1 if last is not None and last[0] == reading else 1
        self._last_reading_and_count[worktree] = (reading, count)
        return count


def find_stalls(worktrees, processes, build_process_names, counter):
    stalls = []
    for worktree in worktrees:
        reading = worktree_reading(worktree, processes, build_process_names)
        if counter.count_reading(worktree, reading) >= IDENTICAL_READINGS_FOR_STALL:
            stalls.append(Stall(worktree, reading))
    return stalls


def watch(worktrees, interval_s, build_process_names, sleep=time.sleep):
    """Returns a Stall for each stalled worktree, or an empty list once every worktree is gone."""
    counter = IdenticalReadingCounter()
    remaining = list(worktrees)
    while True:
        remaining = [worktree for worktree in remaining if worktree.is_dir()]
        if not remaining:
            return []
        stalls = find_stalls(remaining, running_processes(), build_process_names, counter)
        if stalls:
            return stalls
        sleep(interval_s)


def reading_status(reading):
    if reading is None:
        return "git cannot read it"
    if reading.newest_edit_time_s is None:
        newest_edit_status = "no uncommitted files"
    else:
        newest_edit_status = "newest edit " + time.strftime(
            "%H:%M:%S", time.localtime(reading.newest_edit_time_s)
        )
    build_status = "build running" if reading.is_build_running else "no build running"
    return (
        f"HEAD {reading.head[:SHORT_HASH_LENGTH]}, "
        f"{reading.diff_line_count} uncommitted lines, {newest_edit_status}, {build_status}"
    )


def stall_line(stall, interval_s):
    unchanged_time_min = (IDENTICAL_READINGS_FOR_STALL - 1) * interval_s / SECONDS_PER_MINUTE
    return (
        f"STALLED {stall.worktree}: no change for {unchanged_time_min:g} min "
        f"({reading_status(stall.reading)})"
    )


def is_worktree_root(path):
    try:
        root = git_output(path, "rev-parse", "--show-toplevel").strip()
    except (subprocess.CalledProcessError, OSError):
        return False
    return Path(root).resolve() == path.resolve()


def exit_unless_worktree_roots(paths):
    for path in paths:
        if not is_worktree_root(path):
            sys.exit(f"{path} is not the top directory of a git worktree")


def positive_seconds(text):
    seconds = float(text)
    if seconds <= 0:
        raise argparse.ArgumentTypeError(f"{text} is not a positive number of seconds")
    return seconds


def parse_arguments(arguments):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("worktrees", nargs="+", type=Path, metavar="WORKTREE")
    parser.add_argument("--interval-s", type=positive_seconds, default=DEFAULT_INTERVAL_S)
    parser.add_argument(
        "--build-process",
        action="append",
        dest="build_process_names",
        metavar="NAME",
        help=f"repeatable, default {' '.join(DEFAULT_BUILD_PROCESS_NAMES)}",
    )
    options = parser.parse_args(arguments)
    options.build_process_names = frozenset(
        options.build_process_names or DEFAULT_BUILD_PROCESS_NAMES
    )
    return options


def main(arguments=None):
    options = parse_arguments(arguments)
    exit_unless_worktree_roots(options.worktrees)
    stalls = watch(options.worktrees, options.interval_s, options.build_process_names)
    for stall in stalls:
        print(stall_line(stall, options.interval_s))
    return EXIT_STALLED if stalls else EXIT_ALL_REMOVED


if __name__ == "__main__":
    sys.exit(main())
