import subprocess
import json
import os
import pytest

# Path to the compiled C++ executable
EXE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "bin", "SmartLogisticsCore.exe")

def run_packer(input_data):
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

def test_overweight():
    """Verify that a package exceeding the maximum vehicle weight is not loaded."""
    input_data = {
        "mode": "pack",
        "vehicles": [
            {"id": "truck_1", "Dx": 5.0, "Dy": 5.0, "Dz": 5.0, "max_weight": 10.0}
        ],
        "packages": [
            {"id": 1, "dx": 2.0, "dy": 2.0, "dz": 2.0, "weight": 15.0} # Weight > 10
        ]
    }
    
    result = run_packer(input_data)
    
    assert result["vehicle_id"] == "truck_1"
    assert result["placed_success"] is False
    assert result["weight_utilization"] == 0.0
    assert result["vol_utilization"] == 0.0
    assert len(result["placements"]) == 0

def test_oversize():
    """Verify that a package exceeding vehicle dimensions is not loaded."""
    input_data = {
        "mode": "pack",
        "vehicles": [
            {"id": "truck_1", "Dx": 3.0, "Dy": 3.0, "Dz": 3.0, "max_weight": 50.0}
        ],
        "packages": [
            {"id": 1, "dx": 4.0, "dy": 2.0, "dz": 2.0, "weight": 5.0} # Length 4 > Dx 3
        ]
    }
    
    result = run_packer(input_data)
    
    assert result["vehicle_id"] == "truck_1"
    assert result["placed_success"] is False
    assert result["vol_utilization"] == 0.0
    assert len(result["placements"]) == 0

def test_perfect_fill():
    """Verify that packages perfectly filling the container are placed at correct grids with 100% utilization."""
    input_data = {
        "mode": "pack",
        "vehicles": [
            {"id": "truck_1", "Dx": 3.0, "Dy": 1.0, "Dz": 1.0, "max_weight": 100.0}
        ],
        "packages": [
            {"id": 1, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 10.0},
            {"id": 2, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 10.0},
            {"id": 3, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 10.0}
        ]
    }
    
    result = run_packer(input_data)
    
    assert result["placed_success"] is True
    assert pytest.approx(result["vol_utilization"]) == 100.0
    assert pytest.approx(result["weight_utilization"]) == 30.0
    assert len(result["placements"]) == 3
    
    # Check placed coordinates: should be (0,0,0), (1,0,0), (2,0,0) in some order
    coords = sorted([(pl["pos"]["x"], pl["pos"]["y"], pl["pos"]["z"]) for pl in result["placements"]])
    assert coords == [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (2.0, 0.0, 0.0)]

def test_multiple_boxes_with_orientations():
    """Verify that multiple odd-shaped boxes are packed using alternative orientations."""
    input_data = {
        "mode": "pack",
        "vehicles": [
            {"id": "truck_1", "Dx": 2.0, "Dy": 2.0, "Dz": 2.0, "max_weight": 100.0}
        ],
        "packages": [
            # Two boxes of 2x1x1 - can fit perfectly in a 2x2x2 space if oriented correctly
            {"id": 1, "dx": 2.0, "dy": 1.0, "dz": 1.0, "weight": 10.0},
            {"id": 2, "dx": 1.0, "dy": 2.0, "dz": 1.0, "weight": 10.0}, # Needs rotation to fit together compactly
            {"id": 3, "dx": 2.0, "dy": 2.0, "dz": 1.0, "weight": 10.0}  # Fills the top layer completely
        ]
    }
    
    result = run_packer(input_data)
    
    assert result["placed_success"] is True
    assert pytest.approx(result["vol_utilization"]) == 100.0
