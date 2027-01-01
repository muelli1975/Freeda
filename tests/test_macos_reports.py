"""Regression checks for the Freeda macOS package diagnostics."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
import unittest

import check_macos_reports as reports


class MacReports(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)

    def test_no_silent_success_without_start_time(self):
        result = run([sys.executable, reports.__file__, str(self.path / 'missing')],
                     capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Missing Freeda launch timestamp', result.stderr)

    def test_ignore_older_and_other_processes(self):
        old = self.path / 'Freeda-old.ips'
        old.write_text('{}')
        os.utime(old, (10, 10))
        (self.path / 'Other.ips').write_text('{}')
        with redirect_stdout(StringIO()):
            reports.check(self.path, 20)

    def test_modern_reports_include_relevant_frames_only(self):
        for header in ('', '{"app_name":"Freeda"}\n'):
            with self.subTest(header=bool(header)):
                detail = dict(pid=98, procLaunch='01:02', captureTime='01:03',
                              procPath='private-path', faultingThread=1,
                              threads=[dict(frames=[dict(symbol="other")]),
                                       dict(frames=[dict(symbol="redraw")])])
                (self.path / 'Freeda.ips').write_text(header + json.dumps(detail, indent=2))
                log = StringIO()
                with redirect_stdout(log), self.assertRaisesRegex(SystemExit, 'reports: 1'):
                    reports.check(self.path, 0)
                self.assertIn('98 01:02 01:03', log.getvalue())
                self.assertIn('redraw', log.getvalue())
                self.assertNotIn('private-path', log.getvalue())
                self.assertNotIn('other', log.getvalue())

    def test_fail_on_legacy_or_unreadable_report(self):
        (self.path / 'Freeda.crash').write_text('legacy')
        (self.path / 'Freeda.ips').write_text('{')
        with redirect_stdout(StringIO()), self.assertRaisesRegex(SystemExit, 'reports: 2'):
            reports.check(self.path, 0)
