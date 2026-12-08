"""Verify connection-record-timeline through its installed CLI."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path



def command(*args, expected=0, input=None, cwd=None):
    """Run the installed command and require the expected exit status."""
    result = subprocess.run(["connection-record-timeline", *args], input=input, text=True, cwd=cwd,
                            capture_output=True, timeout=12)
    if result.returncode != expected:
        raise AssertionError(f"status {result.returncode}: {result.stderr}")
    return result


class CommandTests(unittest.TestCase):
    """Exercise the external command and its resulting state."""


    def test_timeline_and_corruption(self):
        """Check exact TSV output and reject a corrupt record without replacing it."""
        with tempfile.TemporaryDirectory() as work:
            incoming, outgoing = (Path(work) / name for name in ("record.ndjson", "timeline.tsv"))
            first = '{"at":"2026-03-01T11:00:00+01:00","connection":"lab-42","event":"open"}\n'
            incoming.write_text(first + '{"at":"2026-03-01T10:01:00Z","connection":"lab-42","event":"close"}\n')
            command(incoming, outgoing)
            expected = "timestamp_utc\tconnection\tevent\n2026-03-01T10:00:00Z\tlab-42\topen\n2026-03-01T10:01:00Z\tlab-42\tclose\n"
            self.assertEqual(outgoing.read_text(), expected)
            incoming.write_text(first + "broken")
            self.assertIn("line 2:", command(incoming, outgoing, expected=2).stderr)
            self.assertEqual(outgoing.read_text(), expected)
            absent = Path(work) / "absent.tsv"
            command(incoming, absent, expected=2)
            self.assertFalse(absent.exists())
        print(expected, end="")


if __name__ == "__main__":
    unittest.main()
