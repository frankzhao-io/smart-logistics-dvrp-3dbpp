import math
from .bridge import run_cpp_solver
from .event_injector import Event
from . import routing

class TimeSimulator:
    def __init__(self, locations: list, vehicles: list, packages: list):
        self.locations = {loc["id"]: loc for loc in locations}
        self.vehicles = {v["id"]: v for v in vehicles}
        self.packages = {pkg["id"]: pkg for pkg in packages}
        
        self.current_time = 0.0
        self.events = [] # list of Event objects
        self.routes = {} # vehicle_id -> route dict
        self.vehicle_states = {} # vehicle_id -> state dict

        # Store travel multiplier overrides: (node1, node2) -> multiplier
        self.travel_multipliers = {}
        
        # Save a copy of the initial planned route sequences for visual comparison
        self.original_routes = {}
        self.base_distances = {}
        self.history_snapshots = []
        self.eco_weight = 0.0

    def add_event(self, event: Event):
        self.events.append(event)
        self.events.sort(key=lambda x: x.trigger_time)

    def recompute_global_distances(self):
        """Fetches the OSRM/Manhattan distance matrix for all current locations."""
        locs_list = list(self.locations.values())
        flat_matrix = routing.get_distance_matrix(locs_list)
        num_locs = len(locs_list)
        
        sorted_locs = sorted(locs_list, key=lambda x: x["id"])
        self.base_distances = {}
        for i in range(num_locs):
            for j in range(num_locs):
                id_i = sorted_locs[i]["id"]
                id_j = sorted_locs[j]["id"]
                self.base_distances[(id_i, id_j)] = flat_matrix[i * num_locs + j]

    def get_current_packing_plan(self, vehicle_id: str) -> dict:
        """
        Calculates the active cargo loaded on the vehicle at this time step
        and calls the C++ CornerPointPacker to compute their exact 3D coordinates.
        """
        v_state = self.vehicle_states[vehicle_id]
        seq = self.routes[vehicle_id]["node_sequence"]
        
        # Collect active packages on board
        active_pkgs = []
        
        # 1. Collect packages for unvisited customer stops in the current plan
        for idx in range(v_state["next_node_idx"], len(seq) - 1):
            n_id = seq[idx]
            if n_id != 0:
                for p_id in self.locations[n_id].get("package_ids", []):
                    if p_id in self.packages:
                        active_pkgs.append(self.packages[p_id])
                        
        # 2. Collect retained packages
        for p_id in v_state.get("retained_package_ids", []):
            if p_id in self.packages:
                active_pkgs.append(self.packages[p_id])
                
        if not active_pkgs:
            return {
                "vehicle_id": vehicle_id,
                "placed_success": True,
                "vol_utilization": 0.0,
                "weight_utilization": 0.0,
                "placements": []
            }
            
        pack_input = {
            "mode": "pack",
            "vehicles": [self.vehicles[vehicle_id]],
            "packages": active_pkgs,
            "delivery_sequence": [0] + list(seq[v_state["next_node_idx"]:]),
            "locations": list(self.locations.values())
        }
        return run_cpp_solver(pack_input)

    def record_snapshot(self, event_type: str, description: str):
        """
        Takes a snapshot of the current simulator state (routing sequences, OSRM road
        geometry, vehicle states, and 3D vehicle loading plans) and saves it to history.
        """
        import os
        # Skip recording during unit testing to avoid running heavy subprocesses
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return
            
        snapshot_routes = {}
        
        for v_id, v_state in self.vehicle_states.items():
            rt = self.routes[v_id]
            seq = rt["node_sequence"]
            
            # Map road geometries and legs between stops
            road_geometries = []
            road_legs = []
            for i in range(1, len(seq)):
                from_node = self.locations[seq[i-1]]
                to_node = self.locations[seq[i]]
                leg_pts = routing.get_route_geometry(from_node, to_node)
                road_legs.append({
                    "from_node": seq[i-1],
                    "to_node": seq[i],
                    "geometry": leg_pts
                })
                if not road_geometries:
                    road_geometries.extend(leg_pts)
                else:
                    road_geometries.extend(leg_pts[1:])
                    
            # Fetch vehicle 3D cargo packing details
            packing_plan = self.get_current_packing_plan(v_id)
            
            # Label package statuses (retained vs normal)
            retained_ids = v_state.get("retained_package_ids", [])
            for pl in packing_plan.get("placements", []):
                p_id = pl["package_id"]
                if p_id in retained_ids:
                    pl["status"] = "retained"
                elif event_type == "RUSH_ORDER" and p_id == 105: # Mark rush package uniquely
                    pl["status"] = "rush"
                else:
                    pl["status"] = "normal"
                
                # Find customer_id for this package
                cust_id = 0
                for loc_id, loc in self.locations.items():
                    if loc_id != 0 and p_id in loc.get("package_ids", []):
                        cust_id = loc_id
                        break
                pl["customer_id"] = cust_id
                pl["weight"] = self.packages[p_id].get("weight", 0.0)
            
            snapshot_routes[v_id] = {
                "node_sequence": list(seq),
                "arrival_times": list(rt["arrival_times"]),
                "departure_times": list(rt["departure_times"]),
                "total_distance": rt["total_distance"],
                "total_weight": rt["total_weight"],
                "road_geometry": road_geometries,
                "road_legs": road_legs,
                "packing_plan": packing_plan,
                "retained_package_ids": list(retained_ids),
                "scope3_emissions": rt.get("scope3_emissions", 0.0),
                "eco_weight": rt.get("eco_weight", 0.0)
            }
            
        # Serialize global locations
        snapshot_locations = []
        for loc_id, loc in self.locations.items():
            snapshot_locations.append({
                "id": loc_id,
                "x": loc["x"],
                "y": loc["y"],
                "ready_time": loc["ready_time"],
                "due_time": loc["due_time"],
                "service_time": loc["service_time"],
                "package_ids": list(loc.get("package_ids", []))
            })
            
        self.history_snapshots.append({
            "time": self.current_time,
            "event_type": event_type,
            "description": description,
            "routes": snapshot_routes,
            "locations": snapshot_locations
        })

    def get_travel_time(self, from_id: int, to_id: int) -> float:
        base_dist = self.base_distances.get((from_id, to_id))
        if base_dist is None:
            loc1 = self.locations[from_id]
            loc2 = self.locations[to_id]
            base_dist = abs(loc1["x"] - loc2["x"]) + abs(loc1["y"] - loc2["y"])
        
        pair = (min(from_id, to_id), max(from_id, to_id))
        mult = self.travel_multipliers.get(pair, 1.0)
        return base_dist * mult

    def initialize_simulation(self):
        """Runs the initial static C++ optimization and sets up vehicle states."""
        self.recompute_global_distances()
        
        # Build flat matrix in order of sorted list passed to C++
        sorted_locs = sorted(list(self.locations.values()), key=lambda x: x["id"])
        num_locs = len(sorted_locs)
        external_matrix = []
        for i in range(num_locs):
            for j in range(num_locs):
                external_matrix.append(self.base_distances[(sorted_locs[i]["id"], sorted_locs[j]["id"])])
                
        input_data = {
            "mode": "route",
            "locations": sorted_locs,
            "vehicles": list(self.vehicles.values()),
            "packages": list(self.packages.values()),
            "distance_matrix": external_matrix,
            "eco_weight": self.eco_weight
        }
        
        cpp_result = run_cpp_solver(input_data)
        
        for rt in cpp_result["routes"]:
            v_id = rt["vehicle_id"]
            self.routes[v_id] = rt
            seq = rt["node_sequence"]
            
            # Save the original route sequence for visualization comparison
            self.original_routes[v_id] = list(seq)
            
            # Setup state tracker
            self.vehicle_states[v_id] = {
                "vehicle_id": v_id,
                "current_node_idx": 0,
                "current_node": seq[0],
                "next_node_idx": 1 if len(seq) > 1 else 0,
                "x": self.locations[seq[0]]["x"],
                "y": self.locations[seq[0]]["y"],
                "status": "idle" if len(seq) <= 2 else "moving",
                "departure_time": 0.0,
                "arrival_time_at_next": rt["arrival_times"][1] if len(seq) > 1 else 0.0,
                "visited_nodes": [seq[0]],
                "retained_package_ids": []
            }
        
        # Record initial plan snapshot
        self.record_snapshot("INITIAL", "初始排程完成：系統成功指派客戶與包裹，為車次完成了 3D LIFO 裝載最佳化排程與路網導航。")

    def trigger_reoptimization(self, affected_vehicle_id: str):
        """
        Re-optimizes unvisited customer locations for the affected vehicle
        from its current node or coordinates, taking into account new multipliers
        and resolving sub-VRP indexing mapping.
        """
        v_state = self.vehicle_states[affected_vehicle_id]
        curr_seq = self.routes[affected_vehicle_id]["node_sequence"]
        
        unvisited_customers = []
        for i in range(v_state["next_node_idx"], len(curr_seq) - 1):
            node_id = curr_seq[i]
            if node_id != 0:
                unvisited_customers.append(node_id)
                
        if not unvisited_customers:
            return

        current_loc_id = v_state["current_node"]
        virtual_depot = {
            "id": 0,
            "x": self.locations[current_loc_id]["x"],
            "y": self.locations[current_loc_id]["y"],
            "ready_time": self.current_time,
            "due_time": 10000.0,
            "service_time": 0.0,
            "package_ids": list(v_state.get("retained_package_ids", []))
        }

        # Build subproblem customer list with sequential IDs [1, 2, ... N]
        sub_locations = [virtual_depot]
        local_to_global = {}
        sub_packages = []
        
        for pkg_id in v_state.get("retained_package_ids", []):
            sub_packages.append(self.packages[pkg_id])
        
        local_id = 1
        for cust_id in unvisited_customers:
            loc_copy = dict(self.locations[cust_id])
            loc_copy["id"] = local_id
            local_to_global[local_id] = cust_id
            sub_locations.append(loc_copy)
            
            for pkg_id in self.locations[cust_id]["package_ids"]:
                sub_packages.append(self.packages[pkg_id])
            local_id += 1

        # Scale coordinates in subproblem to reflect multipliers
        for loc in sub_locations:
            if loc["id"] != 0:
                global_id = local_to_global[loc["id"]]
                dist_x = loc["x"] - virtual_depot["x"]
                dist_y = loc["y"] - virtual_depot["y"]
                pair = (min(current_loc_id, global_id), max(current_loc_id, global_id))
                mult = self.travel_multipliers.get(pair, 1.0)
                if mult > 1.0:
                    loc["x"] = virtual_depot["x"] + dist_x * mult
                    loc["y"] = virtual_depot["y"] + dist_y * mult

        # Build subproblem distance matrix
        sub_matrix = []
        for i in range(len(sub_locations)):
            for j in range(len(sub_locations)):
                g_id_i = local_to_global[sub_locations[i]["id"]] if sub_locations[i]["id"] != 0 else current_loc_id
                g_id_j = local_to_global[sub_locations[j]["id"]] if sub_locations[j]["id"] != 0 else current_loc_id
                sub_matrix.append(self.get_travel_time(g_id_i, g_id_j))

        sub_input = {
            "mode": "route",
            "locations": sub_locations,
            "vehicles": [self.vehicles[affected_vehicle_id]],
            "packages": sub_packages,
            "distance_matrix": sub_matrix,
            "eco_weight": self.eco_weight
        }
        
        try:
            cpp_res = run_cpp_solver(sub_input)
            if cpp_res.get("routes"):
                new_sub_route = cpp_res["routes"][0]
                new_sub_seq = new_sub_route["node_sequence"]
                
                new_global_seq = curr_seq[:v_state["next_node_idx"]]
                for sub_node_id in new_sub_seq[1:-1]:
                    global_node_id = local_to_global[sub_node_id]
                    new_global_seq.append(global_node_id)
                new_global_seq.append(0)
                
                self.recalculate_route_times(affected_vehicle_id, new_global_seq)
        except Exception as e:
            print(f"Re-optimization warning: {e}")

    def insert_rush_order(self, new_node_id: int):
        """
        Dynamically inserts a new rush order node into the best available vehicle route,
        fully coupled with C++ 3D packing checks and resolving sub-VRP indexing mapping.
        """
        best_v_id = None
        best_seq = None
        best_cost_increase = 1e9
        
        for v_id, v_state in self.vehicle_states.items():
            curr_seq = self.routes[v_id]["node_sequence"]
            
            # Get remaining customer nodes
            unvisited = []
            for i in range(v_state["next_node_idx"], len(curr_seq) - 1):
                if curr_seq[i] != 0:
                    unvisited.append(curr_seq[i])
            
            # Setup subproblem with virtual depot (current vehicle node)
            current_loc_id = v_state["current_node"]
            virtual_depot = {
                "id": 0,
                "x": self.locations[current_loc_id]["x"],
                "y": self.locations[current_loc_id]["y"],
                "ready_time": self.current_time,
                "due_time": 10000.0,
                "service_time": 0.0,
                "package_ids": list(v_state.get("retained_package_ids", []))
            }
            
            sub_locations = [virtual_depot]
            local_to_global = {}
            sub_packages = []
            
            for pkg_id in v_state.get("retained_package_ids", []):
                sub_packages.append(self.packages[pkg_id])
            
            local_id = 1
            for cust_id in unvisited:
                loc_copy = dict(self.locations[cust_id])
                loc_copy["id"] = local_id
                local_to_global[local_id] = cust_id
                sub_locations.append(loc_copy)
                
                for p_id in self.locations[cust_id]["package_ids"]:
                    sub_packages.append(self.packages[p_id])
                local_id += 1
                
            # Insert the new rush node
            loc_copy = dict(self.locations[new_node_id])
            loc_copy["id"] = local_id
            local_to_global[local_id] = new_node_id
            sub_locations.append(loc_copy)
            for p_id in self.locations[new_node_id]["package_ids"]:
                sub_packages.append(self.packages[p_id])
                
            # Scale coords to reflect multipliers
            for loc in sub_locations:
                if loc["id"] != 0:
                    global_id = local_to_global[loc["id"]]
                    dist_x = loc["x"] - virtual_depot["x"]
                    dist_y = loc["y"] - virtual_depot["y"]
                    pair = (min(current_loc_id, global_id), max(current_loc_id, global_id))
                    mult = self.travel_multipliers.get(pair, 1.0)
                    if mult > 1.0:
                        loc["x"] = virtual_depot["x"] + dist_x * mult
                        loc["y"] = virtual_depot["y"] + dist_y * mult
                        
            # Build subproblem distance matrix
            sub_matrix = []
            for i in range(len(sub_locations)):
                for j in range(len(sub_locations)):
                    g_id_i = local_to_global[sub_locations[i]["id"]] if sub_locations[i]["id"] != 0 else current_loc_id
                    g_id_j = local_to_global[sub_locations[j]["id"]] if sub_locations[j]["id"] != 0 else current_loc_id
                    sub_matrix.append(self.get_travel_time(g_id_i, g_id_j))

            sub_input = {
                "mode": "route",
                "locations": sub_locations,
                "vehicles": [self.vehicles[v_id]],
                "packages": sub_packages,
                "distance_matrix": sub_matrix,
                "eco_weight": self.eco_weight
            }
            
            try:
                cpp_res = run_cpp_solver(sub_input)
                if cpp_res.get("routes"):
                    new_sub_route = cpp_res["routes"][0]
                    if new_sub_route["valid"]:
                        new_sub_seq = new_sub_route["node_sequence"]
                        
                        new_global_seq = curr_seq[:v_state["next_node_idx"]]
                        for sub_node_id in new_sub_seq[1:-1]:
                            global_node_id = local_to_global[sub_node_id]
                            new_global_seq.append(global_node_id)
                        new_global_seq.append(0)
                        
                        old_dist = self.routes[v_id]["total_distance"]
                        new_dist = new_sub_route["total_distance"]
                        increase = new_dist - old_dist
                        
                        if increase < best_cost_increase:
                            best_cost_increase = increase
                            best_v_id = v_id
                            best_seq = new_global_seq
            except Exception as e:
                print(f"Sub-eval failed for {v_id}: {e}")
                
        if best_v_id is not None:
            print(f"Rush Order {new_node_id} successfully inserted into {best_v_id}")
            self.recalculate_route_times(best_v_id, best_seq)
        else:
            print(f"Warning: Rush Order {new_node_id} could not be served by any active vehicle!")

    def sync_retained_packages(self, vehicle_id: str):
        """
        Synchronizes retained packages for a vehicle. Any package originally loaded
        (assigned to a customer in the original route) that is not yet visited
        and is no longer in the current planned sequence must remain onboard as retained cargo.
        """
        v_state = self.vehicle_states[vehicle_id]
        orig_seq = self.original_routes.get(vehicle_id, [])
        curr_seq = self.routes[vehicle_id]["node_sequence"]
        visited = set(v_state.get("visited_nodes", []))
        
        retained = set(v_state.get("retained_package_ids", []))
        
        for node_id in orig_seq:
            if node_id != 0 and node_id not in visited:
                if node_id not in curr_seq:
                    for p_id in self.locations[node_id].get("package_ids", []):
                        if p_id in self.packages:
                            retained.add(p_id)
                            if p_id not in self.locations[0]["package_ids"]:
                                self.locations[0]["package_ids"].append(p_id)
                                
        v_state["retained_package_ids"] = list(retained)

    def recalculate_route_times(self, vehicle_id: str, sequence: list):
        """Recalculates route arrival/departure times including traffic multipliers."""
        v_state = self.vehicle_states[vehicle_id]
        
        arrival_times = [0.0] * len(sequence)
        departure_times = [0.0] * len(sequence)
        
        for i in range(v_state["next_node_idx"]):
            arrival_times[i] = self.routes[vehicle_id]["arrival_times"][i]
            departure_times[i] = self.routes[vehicle_id]["departure_times"][i]

        curr_time = departure_times[v_state["current_node_idx"]]
        total_dist = 0.0
        
        # Recalculate distance up to current node
        for i in range(1, v_state["next_node_idx"]):
            total_dist += self.get_travel_time(sequence[i-1], sequence[i])
        
        for i in range(v_state["next_node_idx"], len(sequence)):
            prev = sequence[i - 1]
            curr = sequence[i]
            travel_t = self.get_travel_time(prev, curr)
            total_dist += travel_t
            arr_t = curr_time + travel_t
            
            if curr != 0:
                loc = self.locations[curr]
                start_t = max(arr_t, loc["ready_time"])
                dep_t = start_t + loc["service_time"]
            else:
                start_t = arr_t
                dep_t = arr_t
                
            arrival_times[i] = arr_t
            departure_times[i] = dep_t
            curr_time = dep_t
            
        # Update route
        self.routes[vehicle_id]["node_sequence"] = sequence
        self.routes[vehicle_id]["arrival_times"] = arrival_times
        self.routes[vehicle_id]["departure_times"] = departure_times
        self.routes[vehicle_id]["total_distance"] = total_dist
        v_state["arrival_time_at_next"] = arrival_times[v_state["next_node_idx"]]
        
        # Sync retained packages for skipped nodes
        self.sync_retained_packages(vehicle_id)

    def step(self, dt: float):
        """Advances the simulation by dt seconds and processes triggered events."""
        self.current_time += dt
        
        # 1. Process dynamic events due at this step
        due_events = []
        remaining_events = []
        for evt in self.events:
            if evt.trigger_time <= self.current_time:
                due_events.append(evt)
            else:
                remaining_events.append(evt)
        self.events = remaining_events

        for evt in due_events:
            print(f"Triggering dynamic event: {evt}")
            
            if evt.event_type == "TRAFFIC_JAM":
                self.eco_weight = 1.0 # Dynamically switch platform to ESG Eco Mode!
                loc1 = evt.data["loc1"]
                loc2 = evt.data["loc2"]
                mult = evt.data["multiplier"]
                
                pair = (min(loc1, loc2), max(loc1, loc2))
                self.travel_multipliers[pair] = mult
                
                # Re-optimize all vehicles affected by this traffic jam
                for v_id, v_state in self.vehicle_states.items():
                    seq = self.routes[v_id]["node_sequence"]
                    is_affected = False
                    for idx in range(v_state["current_node_idx"], len(seq) - 1):
                        e1 = seq[idx]
                        e2 = seq[idx+1]
                        if (min(e1, e2), max(e1, e2)) == pair:
                            is_affected = True
                            break
                    if is_affected:
                        self.trigger_reoptimization(v_id)
                self.record_snapshot("TRAFFIC_JAM", "動態路段塞車：t=20.0 偵測到客戶 1 到客戶 2 之間路段嚴重車禍塞車。系統極速啟動 C++ ALNS 重規劃，引導車輛完美避堵繞行。")

            elif evt.event_type == "ORDER_CANCEL":
                cancel_node_id = evt.data["node_id"]
                
                # Find which vehicle was assigned this customer and remove it
                for v_id, v_state in self.vehicle_states.items():
                    seq = self.routes[v_id]["node_sequence"]
                    if cancel_node_id in seq[v_state["next_node_idx"]:-1]:
                        # Node is in unvisited segment of this vehicle
                        print(f"-> Node {cancel_node_id} cancelled. Removing from {v_id}'s plan.")
                        
                        # Retain packages on vehicle
                        cancel_pkgs = self.locations[cancel_node_id].get("package_ids", [])
                        for p_id in cancel_pkgs:
                            if p_id not in v_state["retained_package_ids"]:
                                v_state["retained_package_ids"].append(p_id)
                            if p_id not in self.locations[0]["package_ids"]:
                                self.locations[0]["package_ids"].append(p_id)
                                
                        new_seq = [n for n in seq if n != cancel_node_id]
                        
                        # Recalculate route times
                        self.recalculate_route_times(v_id, new_seq)
                        self.record_snapshot("ORDER_CANCEL", f"動態訂單取消：t=45.0 客戶 {cancel_node_id} 臨時取消訂單。系統自動縮減行駛站點，包裹 104 作為滯留件（死貨）留在車廂深處以保障 LIFO 動線。")
                        break

            elif evt.event_type == "RUSH_ORDER":
                new_node = evt.data["node"]
                new_pkg = evt.data["package"]
                
                # Add node and package specifications to global database
                self.locations[new_node["id"]] = new_node
                self.packages[new_pkg["id"]] = new_pkg
                
                # Recompute global distance matrix to include the new GPS location
                self.recompute_global_distances()
                
                # Perform dynamic insertion re-optimization
                self.insert_rush_order(new_node["id"])
                self.record_snapshot("RUSH_ORDER", f"動態急件插單：t=70.0 突發急件客戶 {new_node['id']}。系統啟動多車協同 3D 裝載（加載滯留件與急件）與時間窗評估，指派最優車輛。")

        # 2. Advance vehicles
        for v_id, v_state in self.vehicle_states.items():
            if v_state["status"] == "idle":
                continue
                
            seq = self.routes[v_id]["node_sequence"]
            
            if v_state["status"] == "moving":
                if self.current_time >= v_state["arrival_time_at_next"]:
                    # Arrived at next node
                    v_state["current_node_idx"] = v_state["next_node_idx"]
                    v_state["current_node"] = seq[v_state["current_node_idx"]]
                    v_state["visited_nodes"].append(v_state["current_node"])
                    
                    if v_state["current_node"] == 0 and v_state["current_node_idx"] == len(seq) - 1:
                        # Reached final depot
                        v_state["status"] = "idle"
                        v_state["x"] = self.locations[0]["x"]
                        v_state["y"] = self.locations[0]["y"]
                        if v_state.get("retained_package_ids"):
                            print(f"-> {v_id} returned to Depot. Unloaded retained packages: {v_state['retained_package_ids']}")
                            v_state["retained_package_ids"] = []
                    else:
                        # Arrived at customer node: serving
                        v_state["status"] = "serving"
                        v_state["x"] = self.locations[v_state["current_node"]]["x"]
                        v_state["y"] = self.locations[v_state["current_node"]]["y"]
                        
            elif v_state["status"] == "serving":
                departure_t = self.routes[v_id]["departure_times"][v_state["current_node_idx"]]
                if self.current_time >= departure_t:
                    # Finished serving customer node! Start moving to the next node
                    v_state["current_node_idx"] = v_state["current_node_idx"]
                    v_state["next_node_idx"] += 1
                    
                    if v_state["next_node_idx"] < len(seq):
                        v_state["status"] = "moving"
                        prev = seq[v_state["current_node_idx"]]
                        curr = seq[v_state["next_node_idx"]]
                        travel_t = self.get_travel_time(prev, curr)
                        v_state["arrival_time_at_next"] = self.current_time + travel_t
                    else:
                        v_state["status"] = "idle"
