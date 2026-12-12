import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT_PATH = Path(__file__).with_name("agent-stall-monitor.py")
module_spec = importlib.util.spec_from_file_location("agent_stall_monitor", SCRIPT_PATH)
monitor = importlib.util.module_from_spec(module_spec)
sys.modules[module_spec.name] = monitor
module_spec.loader.exec_module(monitor)

NO_PROCESSES = []
NO_BUILD_PROCESS_NAMES = frozenset()
INTERVAL_S = monitor.DEFAULT_INTERVAL_S
FAST_INTERVAL_S = 0.1
EDIT_TIME_STEP_S = 60
FAKE_BUILD_PROCESS_NAME = "sleep"
SLEEP_PROCESS_LIFETIME_S = 30


class ScratchWorktree:
    """A git repository with one commit, a tracked file, and target/ ignored."""

    TRACKED_FILE = "tracked.txt"
    IGNORED_FILE = "target/debug/output"
    SUBDIRECTORY = "src"

    def __init__(self):
        self.path = Path(tempfile.mkdtemp()).resolve()
        self.git("init", "--quiet")
        (self.path / ".gitignore").write_text("target/\n")
        (self.path / self.TRACKED_FILE).write_text("one\n")
        (self.path / self.SUBDIRECTORY).mkdir()
        self.commit_all("first")
        self.last_edit_time_s = (self.path / self.TRACKED_FILE).stat().st_mtime

    def git(self, *arguments):
        subprocess.run(
            [
                "git",
                "-C",
                str(self.path),
                "-c",
                "user.name=test",
                "-c",
                "user.email=test@example.com",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=/dev/null",
                *arguments,
            ],
            check=True,
            capture_output=True,
        )

    def commit_all(self, message):
        self.git("add", "--all")
        self.git("commit", "--quiet", "--message", message)

    def write_with_newer_edit_time(self, relative_path, text):
        path = self.path / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.last_edit_time_s += EDIT_TIME_STEP_S
        os.utime(path, (self.last_edit_time_s, self.last_edit_time_s))

    def reading(self):
        return monitor.worktree_reading(self.path, NO_PROCESSES, NO_BUILD_PROCESS_NAMES)

    def detach_from_git(self):
        shutil.rmtree(self.path / ".git")

    def remove(self):
        shutil.rmtree(self.path, ignore_errors=True)


class WorktreeCase(unittest.TestCase):
    def setUp(self):
        self.worktree = self.scratch_worktree()

    def scratch_worktree(self):
        worktree = ScratchWorktree()
        self.addCleanup(worktree.remove)
        return worktree


class WorktreeReading(WorktreeCase):
    def test_untouched_worktree_reads_the_same(self):
        self.assertEqual(self.worktree.reading(), self.worktree.reading())

    def test_editing_a_tracked_file_changes_the_reading(self):
        before = self.worktree.reading()
        self.worktree.write_with_newer_edit_time(ScratchWorktree.TRACKED_FILE, "one\ntwo\n")
        self.assertNotEqual(self.worktree.reading(), before)

    def test_rewriting_a_file_with_the_same_line_count_changes_the_reading(self):
        self.worktree.write_with_newer_edit_time(ScratchWorktree.TRACKED_FILE, "two\n")
        before = self.worktree.reading()
        self.worktree.write_with_newer_edit_time(ScratchWorktree.TRACKED_FILE, "six\n")
        self.assertNotEqual(self.worktree.reading(), before)

    def test_rewriting_an_untracked_file_changes_the_reading(self):
        self.worktree.write_with_newer_edit_time("new.txt", "draft\n")
        before = self.worktree.reading()
        self.worktree.write_with_newer_edit_time("new.txt", "final\n")
        self.assertNotEqual(self.worktree.reading(), before)

    def test_committing_changes_the_reading(self):
        self.worktree.write_with_newer_edit_time(ScratchWorktree.TRACKED_FILE, "one\ntwo\n")
        before = self.worktree.reading()
        self.worktree.commit_all("second")
        self.assertNotEqual(self.worktree.reading(), before)

    def test_ignored_build_output_does_not_change_the_reading(self):
        before = self.worktree.reading()
        self.worktree.write_with_newer_edit_time(ScratchWorktree.IGNORED_FILE, "binary\n")
        self.assertEqual(self.worktree.reading(), before)

    def test_deleted_tracked_file_is_still_read(self):
        (self.worktree.path / ScratchWorktree.TRACKED_FILE).unlink()
        self.assertIsNotNone(self.worktree.reading())

    def test_worktree_git_cannot_read_has_no_reading(self):
        self.worktree.detach_from_git()
        self.assertIsNone(self.worktree.reading())


class DiffLineCount(unittest.TestCase):
    def test_adds_added_and_deleted_lines_and_skips_binary_files(self):
        numstat = "3\t1\tsrc/a.rs\n-\t-\timage.png\n0\t5\tsrc/b.rs\n"
        self.assertEqual(monitor.diff_line_count(numstat), 3 + 1 + 0 + 5)

    def test_empty_numstat_counts_zero_lines(self):
        self.assertEqual(monitor.diff_line_count(""), 0)


class ParseProcessListing(unittest.TestCase):
    def test_reads_pid_and_name_and_drops_the_directory_of_a_command_path(self):
        listing = "    1 systemd\n 4242 /usr/bin/cargo\n"
        self.assertEqual(
            monitor.parse_process_listing(listing),
            [monitor.Process(1, "systemd"), monitor.Process(4242, "cargo")],
        )

    def test_line_without_a_pid_is_skipped(self):
        listing = " 4242 odd\nname tail\n 4243 cargo\n"
        self.assertEqual(
            [process.pid for process in monitor.parse_process_listing(listing)],
            [4242, 4243],
        )


@unittest.skipUnless(Path("/proc/self/cwd").exists(), "needs /proc to read working directories")
class IsBuildRunning(WorktreeCase):
    def start_sleep_process(self, working_directory):
        process = subprocess.Popen(
            ["sleep", str(SLEEP_PROCESS_LIFETIME_S)], cwd=working_directory
        )
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return process

    def is_build_running_named(self, process_name):
        return monitor.is_build_running(
            self.worktree.path, monitor.running_processes(), frozenset({process_name})
        )

    def test_process_inside_the_worktree_counts_as_a_running_build(self):
        self.start_sleep_process(self.worktree.path)
        self.assertTrue(self.is_build_running_named(FAKE_BUILD_PROCESS_NAME))

    def test_process_outside_the_worktree_does_not_count_as_a_running_build(self):
        self.start_sleep_process(self.scratch_worktree().path)
        self.assertFalse(self.is_build_running_named(FAKE_BUILD_PROCESS_NAME))

    def test_process_with_another_name_does_not_count_as_a_running_build(self):
        self.start_sleep_process(self.worktree.path)
        self.assertFalse(self.is_build_running_named("cargo"))

    def test_process_that_has_exited_does_not_count_as_a_running_build(self):
        process = self.start_sleep_process(self.worktree.path)
        process.kill()
        process.wait()
        exited = monitor.Process(process.pid, FAKE_BUILD_PROCESS_NAME)
        self.assertFalse(
            monitor.is_build_running(
                self.worktree.path, [exited], frozenset({FAKE_BUILD_PROCESS_NAME})
            )
        )

    def test_running_build_is_part_of_the_reading(self):
        self.start_sleep_process(self.worktree.path)
        reading_with_build = monitor.worktree_reading(
            self.worktree.path,
            monitor.running_processes(),
            frozenset({FAKE_BUILD_PROCESS_NAME}),
        )
        self.assertNotEqual(reading_with_build, self.worktree.reading())


class Watch(WorktreeCase):
    def watch(self, worktrees, sleep):
        paths = [worktree.path for worktree in worktrees]
        return monitor.watch(paths, INTERVAL_S, NO_BUILD_PROCESS_NAMES, sleep=sleep)

    def test_unchanged_worktree_stalls_after_one_interval(self):
        sleep_intervals_s = []
        [stall] = self.watch([self.worktree], sleep_intervals_s.append)
        self.assertEqual(stall.worktree, self.worktree.path)
        self.assertEqual(sleep_intervals_s, [INTERVAL_S])

    def test_changing_worktree_never_stalls_and_watch_ends_when_it_is_removed(self):
        edit_texts = iter(["a\n", "b\n", "c\n"])

        def edit_then_remove(_interval_s):
            text = next(edit_texts, None)
            if text is None:
                self.worktree.remove()
            else:
                self.worktree.write_with_newer_edit_time(ScratchWorktree.TRACKED_FILE, text)

        self.assertEqual(self.watch([self.worktree], edit_then_remove), [])

    def test_stall_after_progress_is_counted_from_the_last_change(self):
        sleep_intervals_s = []

        def edit_during_first_sleep(interval_s):
            if not sleep_intervals_s:
                self.worktree.write_with_newer_edit_time(ScratchWorktree.TRACKED_FILE, "a\n")
            sleep_intervals_s.append(interval_s)

        [stall] = self.watch([self.worktree], edit_during_first_sleep)
        self.assertEqual(stall.reading, self.worktree.reading())
        self.assertEqual(len(sleep_intervals_s), 2)

    def test_only_the_stalled_worktree_is_reported(self):
        busy_worktree = self.scratch_worktree()
        edit_count = 0

        def edit_busy_worktree(_interval_s):
            nonlocal edit_count
            edit_count += 1
            busy_worktree.write_with_newer_edit_time(
                ScratchWorktree.TRACKED_FILE, f"{edit_count}\n"
            )

        stalls = self.watch([self.worktree, busy_worktree], edit_busy_worktree)
        self.assertEqual([stall.worktree for stall in stalls], [self.worktree.path])

    def test_removed_worktree_is_dropped_while_another_is_still_watched(self):
        removed_worktree = self.scratch_worktree()
        stalls = self.watch(
            [removed_worktree, self.worktree], lambda _interval_s: removed_worktree.remove()
        )
        self.assertEqual([stall.worktree for stall in stalls], [self.worktree.path])

    def test_one_failed_read_is_not_a_stall_and_does_not_end_the_watch(self):
        reading = self.worktree.reading()
        sleep_intervals_s = []
        with mock.patch.object(
            monitor, "worktree_reading", side_effect=[None, reading, reading]
        ):
            [stall] = self.watch([self.worktree], sleep_intervals_s.append)
        self.assertEqual(stall.reading, reading)
        self.assertEqual(len(sleep_intervals_s), 2)

    def test_worktree_git_cannot_read_twice_is_reported(self):
        self.worktree.detach_from_git()
        sleep_intervals_s = []
        [stall] = self.watch([self.worktree], sleep_intervals_s.append)
        self.assertIsNone(stall.reading)
        self.assertEqual(sleep_intervals_s, [INTERVAL_S])
        self.assertIn("git cannot read it", monitor.stall_line(stall, INTERVAL_S))


class ParseArguments(unittest.TestCase):
    def test_build_process_names_default_to_the_rust_toolchain(self):
        options = monitor.parse_arguments(["worktree"])
        self.assertEqual(
            options.build_process_names, frozenset(monitor.DEFAULT_BUILD_PROCESS_NAMES)
        )

    def test_named_build_processes_replace_the_default(self):
        options = monitor.parse_arguments(
            ["worktree", "--build-process", "make", "--build-process", "cc"]
        )
        self.assertEqual(options.build_process_names, frozenset({"make", "cc"}))


class Main(WorktreeCase):
    def run_script(self, *arguments):
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *arguments], capture_output=True, text=True
        )

    def assert_refused(self, result):
        self.assertNotIn(result.returncode, (monitor.EXIT_ALL_REMOVED, monitor.EXIT_STALLED))
        self.assertEqual(result.stdout, "")

    def test_stall_prints_one_line_and_exits_with_the_stall_code(self):
        result = self.run_script("--interval-s", str(FAST_INTERVAL_S), str(self.worktree.path))
        self.assertEqual(result.returncode, monitor.EXIT_STALLED, result.stderr)
        [line] = result.stdout.splitlines()
        self.assertIn(str(self.worktree.path), line)

    def test_path_outside_any_worktree_is_refused_before_watching(self):
        with tempfile.TemporaryDirectory() as not_a_worktree:
            result = self.run_script(not_a_worktree)
        self.assert_refused(result)
        self.assertIn("not the top directory of a git worktree", result.stderr)

    def test_subdirectory_of_a_worktree_is_refused(self):
        result = self.run_script(str(self.worktree.path / ScratchWorktree.SUBDIRECTORY))
        self.assert_refused(result)
        self.assertIn("not the top directory of a git worktree", result.stderr)

    def test_interval_that_is_not_positive_is_refused(self):
        result = self.run_script("--interval-s", "0", str(self.worktree.path))
        self.assert_refused(result)


if __name__ == "__main__":
    unittest.main()
