import pytest
import os
import json
from simulator.benchmark_parser import BenchmarkParser
from simulator.bridge import run_cpp_solver
from visualization.draw_3d_box import draw_3d_loading
from visualization.draw_gantt import generate_route_map
import time

def test_solomon_parsing_and_profiling(tmp_path):
    """
    Creates a mock Solomon VRPTW text file, parses it, executes C++ solver,
    measures timing to ensure it runs under 500ms, and generates visual HTML maps and 3D PNGs.
    """
    # 1. Create mock Solomon text file
    mock_solomon_content = """MOCK_SOLOMON_INSTANCE

VEHICLE
NUMBER     CAPACITY
   25          200

CUSTOMER
CUST NO.  XCOORD.   YCOORD.    DEMAND   READY TIME   DUE TIME   SERVICE TIME
            
    0      40         50          0          0       960          0
    1      25         85         20        100       200         10
    2      22         75         30        150       250         10
    3      22         85         10         10       100         10
"""
    solomon_file = tmp_path / "R101.txt"
    solomon_file.write_text(mock_solomon_content)
    
    # 2. Parse Solomon text file
    parsed_data = BenchmarkParser.parse_solomon(str(solomon_file))
    
    assert len(parsed_data["locations"]) == 4
    assert len(parsed_data["packages"]) == 3
    assert len(parsed_data["vehicles"]) == 3
    assert parsed_data["vehicles"][0]["max_weight"] == 200.0

    # 3. Profile C++ solver execution speed
    start_time = time.perf_counter()
    result = run_cpp_solver(parsed_data)
    end_time = time.perf_counter()
    
    elapsed_ms = (end_time - start_time) * 1000.0
    print(f"C++ solver execution elapsed: {elapsed_ms:.2f} ms")
    
    # Assert elapsed time is well below 500ms (usually under 5ms for small instances)
    assert elapsed_ms < 500.0
    
    assert len(result["routes"]) >= 1
    
    # 4. Generate 3D Bin Packing Visuals
    # Mock a loading plan based on C++ packer output format for 3D drawing
    mock_loading_plan = {
        "vehicle_id": "truck_1",
        "vol_utilization": 45.0,
        "weight_utilization": 30.0,
        "placements": [
            {"package_id": 1, "pos": {"x": 0.0, "y": 0.0, "z": 0.0}, "dx": 2.0, "dy": 1.0, "dz": 1.0, "orient": 0},
            {"package_id": 2, "pos": {"x": 2.0, "y": 0.0, "z": 0.0}, "dx": 1.0, "dy": 1.0, "dz": 1.0, "orient": 0}
        ]
    }
    
    png_path = os.path.join(str(tmp_path), "loading_truck1.png")
    draw_3d_loading(mock_loading_plan, {"Dx": 3.0, "Dy": 3.0, "Dz": 3.0}, png_path)
    
    assert os.path.exists(png_path)
    assert os.path.getsize(png_path) > 0

    # 5. Generate interactive Folium route map
    html_path = os.path.join(str(tmp_path), "delivery_map.html")
    generate_route_map(result["routes"], parsed_data["locations"], html_path)
    
    assert os.path.exists(html_path)
    assert os.path.getsize(html_path) > 0
