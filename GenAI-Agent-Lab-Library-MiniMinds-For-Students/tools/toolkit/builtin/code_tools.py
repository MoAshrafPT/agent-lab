from tools.decorator import tool
from pathlib import Path
import subprocess

@tool()
def run_python_file(file_path: str) -> dict:
    """
    Run a Python file and return its stdout and stderr.
    Returns output as a dictionary with success/error status and result/message.
    """
    try:
        p = Path(file_path)
        if not p.exists():
            return {"success": False, "error": f"File does not exist: {file_path}"}
        if not p.suffix == ".py":
            return {"success": False, "error": f"File is not a Python file: {file_path}"}
        result = subprocess.run(
            ["python", str(p)],
            capture_output=True,
            text=True,
            timeout=60
        )
        output = result.stdout + result.stderr
        return {"success": True, "result": output.strip()}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Execution timed out (60s limit)"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@tool()
def run_pytest_tests(directory: str = ".") -> dict:
    """
    Run pytest in the given directory and return its output.
    Returns output as a dictionary with success/error status and result/message.
    """
    try:
        p = Path(directory)
        if not p.exists():
            return {"success": False, "error": f"Directory does not exist: {directory}"}
        if not p.is_dir():
            return {"success": False, "error": f"Path is not a directory: {directory}"}
        result = subprocess.run(
            ["python", "-m", "pytest", str(p), "-v"],
            capture_output=True,
            text=True,
            timeout=300
        )
        output = result.stdout + result.stderr
        return {"success": True, "result": output.strip()}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Test execution timed out (300s limit)"}
    except Exception as e:
        return {"success": False, "error": str(e)}
