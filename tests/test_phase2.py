import subprocess
import json
import os
import pytest

# Path to the compiled C++ executable
EXE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "bin", "SmartLogisticsCore.exe")

def run_solver(input_data):
    """Helper to run the C++ executable, feed JSON to stdin, and return parsed JSON stdout."""
    assert os.path.exists(EXE_PATH), f"C++ executable not found at {EXE_PATH}. Please compile first."
    
    process = subprocess.Popen(
        [EXE_PATH],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    stdout_data, stderr_data = process.communicate(input=json.dumps(input_data))
    
    if process.returncode != 0:
        raise RuntimeError(f"C++ core crashed with code {process.returncode}.\nStderr: {stderr_data}")
        
    try:
        return json.loads(stdout_data)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse C++ stdout as JSON: {stdout_data}\nError: {e}")

def test_time_window_waiting():
    """Verify that early arrival at a node correctly triggers waiting time."""
    input_data = {
        "mode": "route",
        "locations": [
            {"id": 0, "x": 0.0, "y": 0.0, "ready_time": 0.0, "due_time": 500.0, "service_time": 0.0, "package_ids": []},
            {"id": 1, "x": 3.0, "y": 0.0, "ready_time": 10.0, "due_time": 100.0, "service_time": 5.0, "package_ids": [1]}
        ],
        "vehicles": [
            {"id": "truck_1", "Dx": 3.0, "Dy": 3.0, "Dz": 3.0, "max_weight": 50.0}
        ],
        "packages": [
            {"id": 1, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 10.0}
        ]
    }
    
    result = run_solver(input_data)
    
    assert len(result["routes"]) == 1
    route = result["routes"][0]
    
    assert route["vehicle_id"] == "truck_1"
    assert route["node_sequence"] == [0, 1, 0]
    assert route["valid"] is True
    assert pytest.approx(route["total_distance"]) == 6.0 # 0 -> 1 (3) + 1 -> 0 (3)
    assert pytest.approx(route["total_weight"]) == 10.0
    
    # Arrival/departure times sequence:
    # Node 0 (depot): arrival 0, departure 0
    # Node 1: arrival 3.0 (dist=3.0), ready_time is 10.0 -> wait -> start service at 10.0 -> departure = 10.0 + 5.0 (service) = 15.0
    # Node 0 (depot): arrival = 15.0 + 3.0 = 18.0, departure = 18.0
    assert pytest.approx(route["arrival_times"][0]) == 0.0
    assert pytest.approx(route["departure_times"][0]) == 0.0
    
    assert pytest.approx(route["arrival_times"][1]) == 3.0
    assert pytest.approx(route["departure_times"][1]) == 15.0
    
    assert pytest.approx(route["arrival_times"][2]) == 18.0
    assert pytest.approx(route["departure_times"][2]) == 18.0

def test_time_window_violation():
    """Verify that a node that cannot be served without violating time windows results in an invalid route or separation."""
    input_data = {
        "mode": "route",
        "locations": [
            {"id": 0, "x": 0.0, "y": 0.0, "ready_time": 0.0, "due_time": 500.0, "service_time": 0.0, "package_ids": []},
            {"id": 1, "x": 5.0, "y": 0.0, "ready_time": 0.0, "due_time": 2.0, "service_time": 5.0, "package_ids": [1]} # Due time 2.0 < Arrival 5.0
        ],
        "vehicles": [
            {"id": "truck_1", "Dx": 3.0, "Dy": 3.0, "Dz": 3.0, "max_weight": 50.0}
        ],
        "packages": [
            {"id": 1, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 10.0}
        ]
    }
    
    result = run_solver(input_data)
    
    # The route generated will either be marked as invalid (due to window violation) or node remains unserved.
    assert len(result["routes"]) >= 1
    route = result["routes"][0]
    assert route["valid"] is False

def test_capacity_split():
    """Verify that multiple customers are served by separate vehicles if weight capacity is exceeded."""
    input_data = {
        "mode": "route",
        "locations": [
            {"id": 0, "x": 0.0, "y": 0.0, "ready_time": 0.0, "due_time": 500.0, "service_time": 0.0, "package_ids": []},
            {"id": 1, "x": 1.0, "y": 0.0, "ready_time": 0.0, "due_time": 100.0, "service_time": 1.0, "package_ids": [1]}, # Weight 15
            {"id": 2, "x": 2.0, "y": 0.0, "ready_time": 0.0, "due_time": 100.0, "service_time": 1.0, "package_ids": [2]}  # Weight 15
        ],
        "vehicles": [
            {"id": "truck_1", "Dx": 3.0, "Dy": 3.0, "Dz": 3.0, "max_weight": 20.0}, # Max Weight 20. Total weight 30 exceeds 20.
            {"id": "truck_2", "Dx": 3.0, "Dy": 3.0, "Dz": 3.0, "max_weight": 20.0}
        ],
        "packages": [
            {"id": 1, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 15.0},
            {"id": 2, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 15.0}
        ]
    }
    
    result = run_solver(input_data)
    
    # Should create 2 routes because combined weight (30.0) > 20.0
    assert len(result["routes"]) == 2
    for route in result["routes"]:
        assert route["valid"] is True
        assert len(route["node_sequence"]) == 3 # [0, X, 0]
