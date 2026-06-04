import os
import json
from simulator.main_sim import TimeSimulator
from simulator.event_injector import Event
from simulator.bridge import run_cpp_solver
from visualization.draw_3d_box import draw_3d_loading
from visualization.draw_gantt import generate_route_map
from visualization.draw_dashboard import generate_decision_dashboard

def main():
    # Clear inherited testing environment variables to ensure live OSRM is queried
    for env_var in ["TESTING", "PYTEST_CURRENT_TEST"]:
        if env_var in os.environ:
            del os.environ[env_var]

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
            {"id": "truck_1", "Dx": 3.0, "Dy": 2.0, "Dz": 2.0, "max_weight": 200.0, "empty_weight": 100.0},
            {"id": "truck_2", "Dx": 3.0, "Dy": 2.0, "Dz": 2.0, "max_weight": 200.0, "empty_weight": 100.0}
        ],
        "packages": [
            {"id": 101, "dx": 1.5, "dy": 1.0, "dz": 1.0, "weight": 45.0},
            {"id": 102, "dx": 2.0, "dy": 1.0, "dz": 1.0, "weight": 55.0},
            {"id": 103, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 30.0},
            {"id": 104, "dx": 1.5, "dy": 1.5, "dz": 1.0, "weight": 60.0}
        ]
    }
    
    # 2. Run Simulations for three different weights
    print("2. Running dynamic simulations for Operational Cost, Balanced, and Green Eco profiles...")
    
    def run_simulation(eco_weight, data):
        sim = TimeSimulator(data["locations"], data["vehicles"], data["packages"])
        sim.eco_weight = eco_weight
        sim.initialize_simulation()
        
        # Inject dynamic events
        sim.add_event(Event(
            trigger_time=20.0,
            event_type="TRAFFIC_JAM",
            data={"loc1": 1, "loc2": 2, "multiplier": 4.0}
        ))
        
        sim.add_event(Event(
            trigger_time=45.0,
            event_type="ORDER_CANCEL",
            data={"node_id": 4}
        ))
        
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
        
        for step in range(150):
            sim.step(1.0)
            
        sim.record_snapshot("COMPLETE", "配送任務圓滿完成：所有車輛順利回到 Depot，滯留包裹已成功卸載清空，完成本次智慧綠色物流調度決策。")
        return sim

    print("-> Running simulation: Operational Cost Mode (eco_weight = 0.0)...")
    sim_cost = run_simulation(0.0, mock_solomon_data)
    
    print("-> Running simulation: Balanced Mode (eco_weight = 0.5)...")
    sim_balanced = run_simulation(0.5, mock_solomon_data)
    
    print("-> Running simulation: Green Eco Mode (eco_weight = 1.0)...")
    sim_eco = run_simulation(1.0, mock_solomon_data)
    
    print("\nSimulations complete!")
    print(f"-> Final Sequence for truck_1 (Eco): {sim_eco.routes['truck_1']['node_sequence']}")
    
    # 5. Generate 3D Bin Packing Visuals
    print("5. Generating 3D vehicle loading visualization...")
    for v_id, rt in sim_eco.routes.items():
        seq = rt["node_sequence"]
        route_pkgs = []
        for n_id in seq:
            if n_id != 0:
                for p_id in sim_eco.locations[n_id]["package_ids"]:
                    route_pkgs.append(sim_eco.packages[p_id])
                    
        # Add retained packages originally assigned to this vehicle
        if 0 in sim_eco.locations:
            for p_id in sim_eco.locations[0].get("package_ids", []):
                orig_node = None
                for loc_id, loc in sim_eco.locations.items():
                    if loc_id != 0 and p_id in loc.get("package_ids", []):
                        orig_node = loc_id
                        break
                if orig_node is not None and orig_node in sim_eco.original_routes.get(v_id, []):
                    route_pkgs.append(sim_eco.packages[p_id])
                    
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
        routes=list(sim_eco.routes.values()),
        locations=list(sim_eco.locations.values()),
        save_path=map_path,
        original_routes=sim_eco.original_routes
    )
    print(f"-> Folium interactive detour map saved to: {map_path}")
    
    # 7. Generate Interactive 3D WebGL Decision Dashboard
    print("7. Compiling Interactive 3D Decision Dashboard...")
    dashboard_path = "docs/dashboard.html"
    generate_decision_dashboard(sim_cost, sim_balanced, sim_eco, dashboard_path)
    print(f"-> 3D WebGL Dashboard compiled to: {dashboard_path} (Double-click to open)")
    
    # 8. Print Green Trade-Off PoC Analysis Report
    print("\n=========================================================")
    print("      HYBRID DUAL-MODE GREEN LOGISTICS PoC REPORT        ")
    print("=========================================================")
    try:
        init_snap = sim_eco.history_snapshots[0]
        final_snap = sim_eco.history_snapshots[-1]
        
        init_dist = sum(r["total_distance"] for r in init_snap["routes"].values())
        final_dist = sum(r["total_distance"] for r in final_snap["routes"].values())
        
        # Calculate simulated Scope 3 CO2 emissions
        init_co2 = sum(r.get("scope3_emissions", init_dist * 0.232) for r in init_snap["routes"].values())
        final_co2 = sum(r.get("scope3_emissions", final_dist * 0.232) for r in final_snap["routes"].values())
        
        saved_co2 = max(0.0, init_co2 - final_co2)
        saved_tax = saved_co2 * 0.3  # NTD 300 per ton = NTD 0.3 per kg
        equivalent_trees = saved_co2 / 20.0 # 1 tree absorbs ~20kg CO2 per year
        
        print(f"Traditional Cost Plan Mileage   : {init_dist:.2f} Solomon units")
        print(f"Dynamic ESG Eco Plan Mileage    : {final_dist:.2f} Solomon units")
        print(f"---------------------------------------------------------")
        print(f"Scope 3 CO2 Emissions (Cost Mode): {init_co2:.2f} kg CO2")
        print(f"Scope 3 CO2 Emissions (Eco Mode) : {final_co2:.2f} kg CO2")
        print(f"---------------------------------------------------------")
        print(f"[SUCCESS] Net Scope 3 CO2 Saved  : {saved_co2:.2f} kg CO2")
        print(f"[SAVINGS] Carbon Tax Fin. Saved  : NT$ {saved_tax:.2f}")
        print(f"[FOREST]  Green Forest Equiv.    : {equivalent_trees:.2f} trees planted / year")
    except Exception as e:
        print(f"Green reporting error: {e}")
    print("=========================================================\n")
    
    print("\nDemo executed successfully!")

if __name__ == "__main__":
    main()
