import subprocess
import json
import os

# Relative path from project root to compiled binary
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE_PATH = os.path.join(PROJECT_ROOT, "bin", "SmartLogisticsCore.exe")

def run_cpp_solver(input_data: dict) -> dict:
    """
    Executes the C++ SmartLogisticsCore executable, passes the input dictionary 
    as JSON via standard input, and parses the returned JSON from standard output.
    """
    if not os.path.exists(EXE_PATH):
        raise FileNotFoundError(f"C++ solver executable not found at {EXE_PATH}. Please compile the C++ source files first.")

    process = subprocess.Popen(
        [EXE_PATH],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    stdout_data, stderr_data = process.communicate(input=json.dumps(input_data))
    
    if process.returncode != 0:
        raise RuntimeError(f"C++ core solver failed with exit code {process.returncode}.\nStderr: {stderr_data}")
        
    try:
        return json.loads(stdout_data)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to decode JSON from C++ solver stdout: {stdout_data}\nError: {e}")
