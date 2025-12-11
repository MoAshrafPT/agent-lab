import sys
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

# Import the functions to test
sys.path.append(str(Path(__file__).resolve().parents[3]))  # add repository root to PYTHONPATH
from tools.toolkit.builtin.code_tools import run_python_file, run_pytest_tests


def test_run_python_file_success(tmp_path: Path):
    # Create a temporary python script that prints to stdout and stderr
    script_path = tmp_path / "script.py"
    script_path.write_text(
        "import sys\n"
        "print('stdout line')\n"
        "print('stderr line', file=sys.stderr)\n"
    )
    result = run_python_file(str(script_path))
    assert result["success"] is True
    # The output should contain both lines (stdout and stderr)
    output = result["result"]
    assert "stdout line" in output
    assert "stderr line" in output


def test_run_python_file_nonexistent():
    result = run_python_file("nonexistent_file.py")
    assert result["success"] is False
    assert "does not exist" in result["error"]


def test_run_python_file_wrong_extension(tmp_path: Path):
    # Create a non‑python file
    txt_path = tmp_path / "not_python.txt"
    txt_path.write_text("just some text")
    result = run_python_file(str(txt_path))
    assert result["success"] is False
    assert "not a Python file" in result["error"]


def test_run_pytest_tests_success(tmp_path: Path):
    # Create a temporary test directory with a passing test
    test_dir = tmp_path / "tests"
    test_dir.mkdir()
    (test_dir / "test_sample.py").write_text(
        "def test_pass():\n    assert 1 + 1 == 2\n"
    )
    result = run_pytest_tests(str(test_dir))
    assert result["success"] is True
    # The pytest output should contain the test name and a passed indication
    output = result["result"]
    assert "test_pass" in output
    assert "PASSED" in output.upper()


def test_run_pytest_tests_nonexistent():
    result = run_pytest_tests("nonexistent_dir")
    assert result["success"] is False
    assert "does not exist" in result["error"]


def test_run_pytest_tests_not_a_directory(tmp_path: Path):
    # Create a regular file instead of a directory
    file_path = tmp_path / "some_file.txt"
    file_path.write_text("hello")
    result = run_pytest_tests(str(file_path))
    assert result["success"] is False
    assert "not a directory" in result["error"].lower()
