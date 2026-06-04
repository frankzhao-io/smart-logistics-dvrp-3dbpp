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

    def get_served_count(res):
        served = set()
        for r in res["routes"]:
            for n in r["node_sequence"]:
                if n != 0:
                    served.add(n)
        return len(served)

    served_0 = get_served_count(res_0)
    served_100 = get_served_count(res_100)

    # Total cost = distance + late_penalty + rehandling_penalty + unserved_penalty
    cost_0 = sum(r["total_distance"] + r.get("late_penalty", 0.0) + r.get("rehandling_penalty", 0.0) for r in res_0["routes"]) + (30 - served_0) * 10000.0
    cost_100 = sum(r["total_distance"] + r.get("late_penalty", 0.0) + r.get("rehandling_penalty", 0.0) for r in res_100["routes"]) + (30 - served_100) * 10000.0

    print(f"\n--- ALNS Convergence Test Results ---")
    print(f"Initial Savings (0 iterations) Total Cost: {cost_0:.2f} (Served: {served_0}/30)")
    print(f"Optimized ALNS (100 iterations) Total Cost: {cost_100:.2f} (Served: {served_100}/30)")
    
    # Verify that ALNS successfully optimized and converged to a lower cost solution
    assert cost_100 < cost_0
    assert len(res_100["routes"]) <= len(vehicles)

def math_cos(theta):
    import math
    return math.cos(theta)

def math_sin(theta):
    import math
    return math.sin(theta)
