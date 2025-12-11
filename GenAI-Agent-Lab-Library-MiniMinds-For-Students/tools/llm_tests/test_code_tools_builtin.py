import sys
import types
import textwrap
from pathlib import Path

# Stub loguru module to avoid external dependency
loguru_stub = types.SimpleNamespace(logger=types.SimpleNamespace(debug=lambda *args, **kwargs: None))
sys.modules['loguru'] = loguru_stub

import pytest

# Import the functions to test after stubbing loguru
from tools.toolkit.builtin.code_tools import run_python_file, run_pytest_tests

def test_run_python_file_success(tmp_path: Path):
    script_path = tmp_path / "script.py"
    script_path.write_text(textwrap.dedent("""
        import sys
        print('Hello stdout')
        print('Hello stderr', file=sys.stderr)
    """))
    result = run_python_file(str(script_path))
    assert result["success"] is True
    output = result["result"]
    assert "Hello stdout" in output
    assert "Hello stderr" in output

def test_run_python_file_not_found(tmp_path: Path):
    missing_path = tmp_path / "nonexistent.py"
    result = run_python_file(str(missing_path))
    assert result["success"] is False
    assert "does not exist" in result["error"].lower()

def test_run_python_file_wrong_extension(tmp_path: Path):
    txt_path = tmp_path / "file.txt"
    txt_path.write_text("print('hi')")
    result = run_python_file(str(txt_path))
    assert result["success"] is False
    assert "not a python file" in result["error"].lower()

def test_run_pytest_tests_success(tmp_path: Path):
    test_dir = tmp_path / "tests"
    test_dir.mkdir()
    test_file = test_dir / "test_dummy.py"
    test_file.write_text(textwrap.dedent("""
        def test_pass():
            assert 1 + 1 == 2
    """))
    result = run_pytest_tests(str(test_dir))
    assert result["success"] is True
    output = result["result"]
    assert "1 passed" in output.lower()

def test_run_pytest_tests_not_directory(tmp_path: Path):
    file_path = tmp_path / "some_file.txt"
    file_path.write_text("just a file")
    result = run_pytest_tests(str(file_path))
    assert result["success"] is False
    assert "not a directory" in result["error"].lower()

def test_run_pytest_tests_nonexistent_directory(tmp_path: Path):
    nonexist = tmp_path / "no_dir"
    result = run_pytest_tests(str(nonexist))
    assert result["success"] is False
    assert "does not exist" in result["error"].lower()
