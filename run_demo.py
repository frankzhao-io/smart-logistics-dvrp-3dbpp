import os
import json
from simulator.main_sim import TimeSimulator
from simulator.event_injector import Event
from simulator.bridge import run_cpp_solver
from visualization.draw_3d_box import draw_3d_loading
from visualization.draw_gantt import generate_route_map

def main():
    print("=== SmartLogistics-DVRP-3DBPP Dynamic Simulation Demo ===")
    
    # 1. Prepare Solomon Mock Data
    print("1. Preparing benchmark logistics dataset...")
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
    
    # 2. Initialize Simulator
    print("2. Initializing time-stepped simulator...")
    sim = TimeSimulator(mock_solomon_data["locations"], mock_solomon_data["vehicles"], mock_solomon_data["packages"])
    sim.initialize_simulation()
    
    initial_seq = list(sim.routes["truck_1"]["node_sequence"])
    print(f"-> Initial Plan for truck_1: {initial_seq}")

    # 3. Inject Dynamic Events
    print("3. Injecting dynamic logistics events into timeline...")
    # Event 1: Severe traffic jam between Node 3 and Node 1 at t = 20.0 (multiplier = 10x)
    sim.add_event(Event(
        trigger_time=20.0,
        event_type="TRAFFIC_JAM",
        data={"loc1": 3, "loc2": 1, "multiplier": 10.0}
    ))
    
    # Event 2: Order cancel for Customer Node 4 at t = 45.0
    sim.add_event(Event(
        trigger_time=45.0,
        event_type="ORDER_CANCEL",
        data={"node_id": 4}
    ))
    
    # Event 3: Urgent RUSH_ORDER node 5 at t = 70.0 (demands pkg 105)
    rush_node = {
        "id": 5,
        "x": 6.0,
        "y": 6.0,
        "ready_time": 0.0,
        "due_time": 250.0,
        "service_time": 10.0,
        "package_ids": [105]
    }
    rush_pkg = {
        "id": 105,
        "dx": 1.0,
        "dy": 1.0,
        "dz": 1.0,
        "weight": 20.0
    }
    sim.add_event(Event(
        trigger_time=70.0,
        event_type="RUSH_ORDER",
        data={"node": rush_node, "package": rush_pkg}
    ))

    # 4. Advance Simulation steps
    print("4. Advancing simulation time step...")
    for step in range(150): # 150 seconds of simulation
        sim.step(1.0)
        
    print("\nSimulation complete!")
    print(f"-> Final Sequence for truck_1: {sim.routes['truck_1']['node_sequence']}")
    
    # 5. Generate 3D Bin Packing Visuals
    print("5. Generating 3D vehicle loading visualization...")
    for v_id, rt in sim.routes.items():
        seq = rt["node_sequence"]
        route_pkgs = []
        for n_id in seq:
            if n_id != 0:
                for p_id in sim.locations[n_id]["package_ids"]:
                    route_pkgs.append(sim.packages[p_id])
                    
        if route_pkgs:
            pack_input = {
                "mode": "pack",
                "vehicles": [v for v in mock_solomon_data["vehicles"] if v["id"] == v_id],
                "packages": route_pkgs
            }
            pack_res = run_cpp_solver(pack_input)
            img_path = f"docs/loading_{v_id}.png"
            draw_3d_loading(pack_res, pack_input["vehicles"][0], img_path)
            print(f"-> 3D Loading plan image for {v_id} saved to: {img_path}")

    # 6. Generate Mapped Route Detour Comparison
    print("6. Rendering dynamic route comparison on Folium Map...")
    map_path = "docs/delivery_map.html"
    generate_route_map(
        routes=list(sim.routes.values()),
        locations=list(sim.locations.values()),
        save_path=map_path,
        original_routes=sim.original_routes
    )
    print(f"-> Folium interactive detour map saved to: {map_path}")
    print("\nDemo executed successfully!")

if __name__ == "__main__":
    main()
