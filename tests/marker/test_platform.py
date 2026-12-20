"""The platform marker selects only the tests that call real OS behaviour."""

from __future__ import annotations

import subprocess
import sys

_EXPECTED = {
    "tests/test_atomic_write.py::test_lock_file_is_private_and_a_linked_lock_path_is_refused",
    "tests/test_path_resolver.py::TestMatchProjectForPath::test_case_insensitive_match_on_case_insensitive_fs",
    "tests/test_path_resolver.py::TestMatchProjectForPath::test_case_sensitive_no_match_on_linux",
    "tests/test_relocate.py::TestRelocateDb::test_survives_open_connection_on_source",
    "tests/test_relocate.py::TestRelocateDb::test_moves_wal_sidecars_when_present",
}


def test_the_platform_marker_selects_only_the_real_os_tests() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-m", "platform", "--collect-only", "-q", "-p", "no:xdist"],
        capture_output=True,
        text=True,
        check=False,
    )
    collected = {line.split("[")[0] for line in completed.stdout.splitlines() if "::" in line}
    assert collected == _EXPECTED
