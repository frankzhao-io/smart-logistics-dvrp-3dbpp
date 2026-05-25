import os
import json
from simulator.benchmark_parser import BenchmarkParser
from simulator.bridge import run_cpp_solver
from visualization.draw_3d_box import draw_3d_loading
from visualization.draw_gantt import generate_route_map

def main():
    print("=== SmartLogistics-DVRP-3DBPP Demo ===")
    
    # 1. Prepare Solomon Mock Data (or download Solomon file)
    print("1. Preparing benchmark logistics dataset...")
    # Let's create a realistic Solomon benchmark data representing 5 customers around Taipei
    mock_solomon_data = {
        "mode": "route",
        "locations": [
            {"id": 0, "x": 0.0, "y": 0.0, "ready_time": 0.0, "due_time": 1000.0, "service_time": 0.0, "package_ids": []},
            {"id": 1, "x": 10.0, "y": 5.0, "ready_time": 0.0, "due_time": 200.0, "service_time": 15.0, "package_ids": [101]},
            {"id": 2, "x": -5.0, "y": 12.0, "ready_time": 50.0, "due_time": 300.0, "service_time": 15.0, "package_ids": [102]},
            {"id": 3, "x": 8.0, "y": -10.0, "ready_time": 20.0, "due_time": 150.0, "service_time": 15.0, "package_ids": [103]},
            {"id": 4, "x": -12.0, "y": -5.0, "ready_time": 0.0, "due_time": 250.0, "service_time": 15.0, "package_ids": [104]}
        ],
        "vehicles": [
            {"id": "truck_1", "Dx": 3.0, "Dy": 2.0, "Dz": 2.0, "max_weight": 200.0},
            {"id": "truck_2", "Dx": 3.0, "Dy": 2.0, "Dz": 2.0, "max_weight": 200.0}
        ],
        "packages": [
            {"id": 101, "dx": 1.5, "dy": 1.0, "dz": 1.0, "weight": 45.0},
            {"id": 102, "dx": 2.0, "dy": 1.0, "dz": 1.0, "weight": 55.0},
            {"id": 103, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 30.0},
            {"id": 104, "dx": 1.5, "dy": 1.5, "dz": 1.0, "weight": 60.0}
        ]
    }
    
    # 2. Run C++ coupled route optimization solver
    print("2. Running C++ coupled route optimization solver...")
    result = run_cpp_solver(mock_solomon_data)
    print("C++ Solver Output:")
    print(json.dumps(result, indent=4))
    
    # 3. Generate 3D Bin Packing Visuals
    print("3. Generating 3D vehicle loading visualization...")
    # Let's extract placements for truck_1 to draw it
    # We can run the packer directly for truck_1 on packages 101, 103 (which are on route 1)
    # Let's get the routes sequences
    routes = result.get("routes", [])
    
    for idx, rt in enumerate(routes):
        v_id = rt["vehicle_id"]
        seq = rt["node_sequence"]
        
        # Collect packages for this route
        route_pkgs = []
        node_dict = {loc["id"]: loc for loc in mock_solomon_data["locations"]}
        pkg_dict = {pkg["id"]: pkg for pkg in mock_solomon_data["packages"]}
        
        for node_id in seq:
            if node_id != 0:
                for p_id in node_dict[node_id]["package_ids"]:
                    route_pkgs.append(pkg_dict[p_id])
                    
        if route_pkgs:
            # Run C++ solver in pack mode to get detailed placement coordinates
            pack_input = {
                "mode": "pack",
                "vehicles": [v for v in mock_solomon_data["vehicles"] if v["id"] == v_id],
                "packages": route_pkgs
            }
            pack_res = run_cpp_solver(pack_input)
            
            # Save 3D Packing image
            img_path = f"docs/loading_{v_id}.png"
            draw_3d_loading(pack_res, pack_input["vehicles"][0], img_path)
            print(f"-> 3D Loading plan image for {v_id} saved to: {img_path}")

    # 4. Generate Interactive Folium Map
    print("4. Generating interactive Folium route map...")
    map_path = "docs/delivery_map.html"
    generate_route_map(routes, mock_solomon_data["locations"], map_path)
    print(f"-> Folium interactive route map saved to: {map_path}")
    
    print("\nDemo executed successfully! All visual results are ready for review.")

if __name__ == "__main__":
    main()
