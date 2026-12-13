import subprocess
import sys


def test_standalone_execution_does_not_print_generated_password():
    result = subprocess.run(
        [sys.executable, "-m", "core.security_tools"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout == ""
