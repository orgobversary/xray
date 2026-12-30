import argparse
import io
import json
import os
import re
import select
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import code_xray as x


class Terminal(io.StringIO):
    def __init__(self, text="", *, tty=True, encoding="utf-8"):
        super().__init__(text)
        self.tty = tty
        self._encoding = encoding

    @property
    def encoding(self):
        return self._encoding

    def isatty(self):
        return self.tty


class MenuTests(unittest.TestCase):
    def run_menu(self, answers, *, mode="never", status=0):
        output, errors = Terminal(), Terminal()
        text = "\n".join(answers) + "\n" if answers else ""
        with (
            patch("sys.stdin", Terminal(text)),
            patch("sys.stdout", output),
            patch("sys.stderr", errors),
            patch.object(x, "main", return_value=status) as dispatch,
        ):
            result = x.run_menu(argparse.ArgumentParser(prog="code-xray"), mode)
        return result, output.getvalue(), errors.getvalue(), dispatch

    def test_no_arguments_open_menu_only_when_both_streams_are_terminals(self):
        output = Terminal()
        with patch("sys.stdin", Terminal("q\n")), patch("sys.stdout", output):
            self.assertEqual(x.main([]), 0)
        self.assertIn("INSPECTION DESK", output.getvalue())
        for stdin_tty, stdout_tty in ((False, False), (False, True), (True, False)):
            for arguments in ([], ["menu"]):
                with self.subTest(streams=(stdin_tty, stdout_tty), args=arguments):
                    output, errors = Terminal(tty=stdout_tty), Terminal()
                    with (
                        patch("sys.stdin", Terminal(tty=stdin_tty)),
                        patch("sys.stdout", output),
                        patch("sys.stderr", errors),
                        self.assertRaises(SystemExit) as caught,
                    ):
                        x.main(arguments)
                    self.assertEqual(caught.exception.code, 2)
                    self.assertEqual(output.getvalue(), "")
                    self.assertIn("error:", errors.getvalue())

    def test_menu_screen_width_color_and_ascii_fallback(self):
        for columns in (1, 8, 32, 59, 60, 80):
            for rows in (12, 24):
                for unicode in (False, True):
                    with self.subTest(columns=columns, rows=rows, unicode=unicode):
                        settings = dict(columns=columns, rows=rows, unicode=unicode)
                        plain = x.menu_screen(x.TerminalStyle(False), **settings)
                        color = x.menu_screen(x.TerminalStyle(True), **settings)
                        self.assertEqual(re.sub(r"\x1b\[[0-9;]*m", "", color), plain)
                        self.assertLessEqual(max(map(len, plain.splitlines())), columns)
                        if not unicode:
                            self.assertTrue(plain.isascii())
                        self.assertEqual(
                            ".-'''''-." in plain, columns >= 60 and rows >= 24
                        )

    def test_ascii_encoding_uses_ascii_menu_frame(self):
        output = Terminal(encoding="ascii")
        with patch("sys.stdin", Terminal("q\n")), patch("sys.stdout", output):
            self.assertFalse(x.menu_unicode())
            self.assertEqual(x.main(["menu", "--color", "never"]), 0)
        self.assertTrue(output.getvalue().isascii())
        with patch("sys.stdout", Terminal(encoding="unknown-encoding")):
            self.assertFalse(x.menu_unicode())

    def test_quit_help_version_and_invalid_selection_do_not_inspect(self):
        status, output, errors, dispatch = self.run_menu(
            ["invalid", "", "h", "", "v", "", "Q"]
        )
        self.assertEqual(status, 0)
        self.assertIn("Choose 1-4", output)
        self.assertIn("usage:", output)
        self.assertIn(x.VERSION, output)
        self.assertEqual(errors, "")
        dispatch.assert_not_called()

    def test_scan_and_inspect_pass_one_literal_target(self):
        target = "--color=always; $(touch SHOULD_NOT_EXIST) /project with spaces"
        for choice, action in (("1", "scan"), ("2", "inspect")):
            with self.subTest(action=action):
                status, _, _, dispatch = self.run_menu([choice, target, "", "q"])
                self.assertEqual(status, 0)
                dispatch.assert_called_once_with(
                    [action, "--color", "never", "--", target]
                )

    def test_default_target_and_map_views(self):
        for view, flags in (
            ("", []),
            ("2", ["--view", "folders"]),
            ("3", ["--view", "imports"]),
        ):
            with self.subTest(view=view):
                _, _, _, dispatch = self.run_menu(["3", view, "", "", "q"])
                dispatch.assert_called_once_with(
                    ["map", "--color", "never", *flags, "--", "."]
                )
        _, _, _, dispatch = self.run_menu(["1", "", "", "q"])
        dispatch.assert_called_once_with(["scan", "--color", "never", "--", "."])

    def test_rpm_file_and_installed_modes(self):
        for source, flags in (("", []), ("2", ["--installed"])):
            with self.subTest(source=source):
                _, _, _, dispatch = self.run_menu(["4", source, "example.rpm", "", "q"])
                dispatch.assert_called_once_with(
                    ["rpm", "--color", "never", *flags, "--", "example.rpm"]
                )

    def test_back_from_target_and_submenus_does_not_inspect(self):
        for answers in (["1", ":back", "q"], ["3", ":back", "q"], ["4", ":back", "q"]):
            with self.subTest(answers=answers):
                _, _, _, dispatch = self.run_menu(answers)
                dispatch.assert_not_called()

    def test_invalid_submenu_and_target_are_reprompted(self):
        _, output, _, dispatch = self.run_menu(
            ["4", "invalid", "1", "", "bad\x1b[31m.rpm", "ok.rpm", "", "q"]
        )
        self.assertIn("Choose one of:", output)
        self.assertIn("without terminal control characters", output)
        self.assertNotIn("\x1b", output)
        dispatch.assert_called_once_with(["rpm", "--color", "never", "--", "ok.rpm"])

    def test_failure_returns_to_menu_without_claiming_success(self):
        status, output, _, dispatch = self.run_menu(["1", "missing", "", "q"], status=1)
        self.assertEqual(status, 0)
        self.assertIn("Inspection failed", output)
        self.assertEqual(output.count("INSPECTION DESK"), 2)
        dispatch.assert_called_once()

    def test_eof_at_each_prompt_exits_cleanly(self):
        for answers in ([], ["1"], ["3"], ["4"], ["h"], ["1", "."]):
            with self.subTest(answers=answers):
                status, _, errors, _ = self.run_menu(answers)
                self.assertEqual(status, 0)
                self.assertEqual(errors, "")

    def test_keyboard_interrupt_returns_130(self):
        output, errors = Terminal(), Terminal()
        with (
            patch("sys.stdin", Terminal()),
            patch("sys.stdout", output),
            patch("sys.stderr", errors),
            patch("builtins.input", side_effect=KeyboardInterrupt),
        ):
            self.assertEqual(x.run_menu(argparse.ArgumentParser(), "never"), 130)
        self.assertIn("Cancelled.", errors.getvalue())

    def test_existing_color_policy_is_reused(self):
        for mode, extra_env, expected in (
            ("auto", {"TERM": "xterm-256color"}, True),
            ("auto", {"TERM": "dumb"}, False),
            ("auto", {"TERM": "xterm-256color", "NO_COLOR": ""}, False),
            ("never", {"TERM": "xterm-256color"}, False),
            ("always", {"TERM": "dumb", "NO_COLOR": "1"}, True),
        ):
            with self.subTest(mode=mode, environment=extra_env):
                with patch.dict(os.environ, extra_env, clear=True):
                    _, output, _, _ = self.run_menu(["q"], mode=mode)
                self.assertEqual("\x1b[" in output, expected)

    def test_direct_json_and_saved_reports_remain_banner_free_on_a_terminal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "example.py").write_text("raise RuntimeError('never execute')\n")
            for action in ("scan", "inspect"):
                output = Terminal()
                with patch("sys.stdin", Terminal()), patch("sys.stdout", output):
                    self.assertEqual(
                        x.main([action, directory, "--json", "--color", "always"]), 0
                    )
                report = json.loads(output.getvalue())
                self.assertIn("schema_version", report)
                self.assertNotIn("INSPECTION DESK", output.getvalue())
                self.assertNotIn("\x1b", output.getvalue())
                saved = root / (action + ".json")
                output = Terminal()
                with patch("sys.stdin", Terminal()), patch("sys.stdout", output):
                    self.assertEqual(
                        x.main(
                            [
                                action,
                                directory,
                                "--json",
                                "--color",
                                "always",
                                "-o",
                                str(saved),
                            ]
                        ),
                        0,
                    )
                self.assertEqual(output.getvalue(), "")
                self.assertIsInstance(json.loads(saved.read_text()), dict)

    def test_explicit_help_and_version_never_enter_menu(self):
        for arguments in (
            ["--help"],
            ["--version"],
            ["menu", "--help"],
            ["scan", "--help"],
        ):
            output = Terminal()
            with (
                patch("sys.stdin", Terminal()),
                patch("sys.stdout", output),
                self.assertRaises(SystemExit) as caught,
            ):
                x.main(arguments)
            self.assertEqual(caught.exception.code, 0)
            self.assertNotIn("INSPECTION DESK", output.getvalue())


@unittest.skipUnless(os.name == "posix", "PTY smoke tests require a POSIX terminal")
class MenuPtyTests(unittest.TestCase):
    def run_pty(self, arguments, answers=None):
        import errno
        import fcntl
        import pty
        import struct
        import termios

        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        attributes = termios.tcgetattr(slave)
        attributes[3] &= ~termios.ECHO
        termios.tcsetattr(slave, termios.TCSANOW, attributes)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 80, 0, 0))
        environment = os.environ.copy()
        environment.pop("NO_COLOR", None)
        environment.update(TERM="xterm-256color", COLUMNS="80", LINES="30")
        command = [sys.executable, str(Path(x.__file__).resolve()), *arguments]
        try:
            process = subprocess.Popen(
                command, stdin=slave, stdout=slave, stderr=slave, env=environment
            )
        finally:
            os.close(slave)
        output = bytearray()
        deadline = time.monotonic() + 10
        sent = answers is None
        try:
            while time.monotonic() < deadline:
                if select.select([master], [], [], 0.05)[0]:
                    try:
                        chunk = os.read(master, 65536)
                    except OSError as error:
                        if error.errno != errno.EIO:
                            raise
                        break
                    if not chunk:
                        break
                    output.extend(chunk)
                    if not sent and b"Choice > " in output:
                        os.write(master, answers.encode())
                        sent = True
                elif process.poll() is not None:
                    break
            status = process.wait(timeout=max(0.1, deadline - time.monotonic()))
            return status, output.decode("utf-8")
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()

    def test_real_terminal_no_argument_entry_and_quit(self):
        status, output = self.run_pty([], "q\n")
        self.assertEqual(status, 0)
        self.assertIn("INSPECTION DESK", output)
        self.assertIn("\x1b[", output)

    def test_real_terminal_map_round_trip(self):
        with tempfile.TemporaryDirectory(prefix="xray menu ") as directory:
            (Path(directory) / "example.py").write_text(
                "import os\nraise RuntimeError('never execute')\n"
            )
            status, output = self.run_pty(
                ["menu", "--color", "never"], "3\n3\n" + directory + "\n\nq\n"
            )
        self.assertEqual(status, 0)
        self.assertIn("Python imports", output)
        self.assertIn("example.py:1", output)
        self.assertNotIn("\x1b", output)
        self.assertEqual(output.count("INSPECTION DESK"), 2)

    def test_real_terminal_direct_json_is_still_json(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "example.py").write_text("import os\n")
            status, output = self.run_pty(
                ["scan", directory, "--json", "--color", "always"]
            )
        self.assertEqual(status, 0)
        self.assertIsInstance(json.loads(output), dict)
        self.assertNotIn("\x1b", output)


if __name__ == "__main__":
    unittest.main()
