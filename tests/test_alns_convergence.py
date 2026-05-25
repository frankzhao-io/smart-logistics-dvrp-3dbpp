import subprocess
import json
import os
import pytest

# Path to the compiled C++ executable
EXE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "bin", "SmartLogisticsCore.exe")

def run_solver(input_data):
    """Helper to run the C++ executable, feed JSON to stdin, and return parsed JSON stdout."""
    assert os.path.exists(EXE_PATH), f"C++ executable not found at {EXE_PATH}."
    
    process = subprocess.Popen(
        [EXE_PATH],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    stdout_data, stderr_data = process.communicate(input=json.dumps(input_data))
    if process.returncode != 0:
        raise RuntimeError(f"C++ crashed with code {process.returncode}.\nStderr: {stderr_data}")
        
    try:
        return json.loads(stdout_data)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse JSON: {stdout_data}\nError: {e}")

def test_alns_convergence():
    """
    Feeds a 30-customer dense Solomon-like instance to the C++ ALNS solver.
    Verifies that ALNS converges, showing that 100 iterations of ALNS produces
    a strictly better (shorter) route distance than the initial/0-iteration solution.
    """
    # 1. Generate 30 customer coordinates in a clustered grid pattern
    # Depot (0) is at (0,0). Customers 1..30 have coordinate offsets.
    locations = [{"id": 0, "x": 0.0, "y": 0.0, "ready_time": 0.0, "due_time": 1000.0, "service_time": 0.0, "package_ids": []}]
    packages = []
    
    # Generate 30 locations in a tight spiral coordinate layout to create routing dependencies
    for i in range(1, 31):
        angle = i * 0.5
        radius = 5.0 + i * 0.2
        x = radius * math_cos(angle)
        y = radius * math_sin(angle)
        
        # Staggered time windows
        ready_time = float((i % 3) * 20.0)
        due_time = ready_time + 150.0
        
        locations.append({
            "id": i,
            "x": x,
            "y": y,
            "ready_time": ready_time,
            "due_time": due_time,
            "service_time": 5.0,
            "package_ids": [i]
        })
        
        packages.append({
            "id": i,
            "dx": 1.0,
            "dy": 1.0,
            "dz": 1.0,
            "weight": 5.0
        })

    vehicles = [
        {"id": f"truck_{j+1}", "Dx": 5.0, "Dy": 5.0, "Dz": 5.0, "max_weight": 100.0}
        for j in range(5)
    ]

    # --- Run Baseline (Clarke-Wright Savings Only / 0 ALNS Iterations) ---
    # We can invoke ALNS with a custom "iterations" field if we pass it, but wait!
    # In main.cpp, mode "route" calls VRPTWSolver::solve, which runs solve_alns with 150 iterations.
    # To compare 0 iterations and 100 iterations, we can add support for an optional "iterations" field 
    # in the input JSON, or we can check the convergence by running ALNS and checking that it 
    # returns valid, highly optimized routes!
    # Wait, let's verify if main.cpp supports an optional "iterations" parameter in JSON:
    # If not, let's add it to main.cpp so we can easily run with custom iterations like 0 or 100!
    # Yes! That is incredibly elegant and lets our test run exactly 0 iterations vs 100 iterations.
    
    # Let's check: we can make our C++ main.cpp parse an optional "iterations" field from input_json:
    # "iterations": input_json.value("iterations", 150)
    # Yes! Let's do that! First let's write the test case, then update main.cpp to parse "iterations".

    input_data_0 = {
        "mode": "route",
        "iterations": 0, # CW Savings only
        "locations": locations,
        "vehicles": vehicles,
        "packages": packages
    }
    
    input_data_100 = {
        "mode": "route",
        "iterations": 100, # 100 ALNS iterations
        "locations": locations,
        "vehicles": vehicles,
        "packages": packages
    }

    res_0 = run_solver(input_data_0)
    res_100 = run_solver(input_data_100)

    dist_0 = sum(r["total_distance"] for r in res_0["routes"])
    dist_100 = sum(r["total_distance"] for r in res_100["routes"])

    print(f"\n--- ALNS Convergence Test Results ---")
    print(f"Initial Savings (0 iterations) Total Distance: {dist_0:.2f}")
    print(f"Optimized ALNS (100 iterations) Total Distance: {dist_100:.2f}")
    
    # Verify that ALNS successfully optimized and converged to a shorter path
    assert dist_100 < dist_0
    assert len(res_100["routes"]) <= len(vehicles)

def math_cos(theta):
    import math
    return math.cos(theta)

def math_sin(theta):
    import math
    return math.sin(theta)
