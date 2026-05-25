import math
from .bridge import run_cpp_solver
from .event_injector import Event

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

    def add_event(self, event: Event):
        self.events.append(event)
        self.events.sort(key=lambda x: x.trigger_time)

    def get_travel_time(self, from_id: int, to_id: int) -> float:
        loc1 = self.locations[from_id]
        loc2 = self.locations[to_id]
        dx = loc1["x"] - loc2["x"]
        dy = loc1["y"] - loc2["y"]
        base_dist = math.sqrt(dx * dx + dy * dy)
        
        pair = (min(from_id, to_id), max(from_id, to_id))
        mult = self.travel_multipliers.get(pair, 1.0)
        return base_dist * mult

    def initialize_simulation(self):
        """Runs the initial static C++ optimization and sets up vehicle states."""
        input_data = {
            "mode": "route",
            "locations": list(self.locations.values()),
            "vehicles": list(self.vehicles.values()),
            "packages": list(self.packages.values())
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
                "visited_nodes": [seq[0]]
            }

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
            "package_ids": []
        }

        # Build subproblem customer list with sequential IDs [1, 2, ... N]
        sub_locations = [virtual_depot]
        local_to_global = {}
        sub_packages = []
        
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

        sub_input = {
            "mode": "route",
            "locations": sub_locations,
            "vehicles": [self.vehicles[affected_vehicle_id]],
            "packages": sub_packages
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
                "package_ids": []
            }
            
            sub_locations = [virtual_depot]
            local_to_global = {}
            sub_packages = []
            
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
                        
            sub_input = {
                "mode": "route",
                "locations": sub_locations,
                "vehicles": [self.vehicles[v_id]],
                "packages": sub_packages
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

            elif evt.event_type == "ORDER_CANCEL":
                cancel_node_id = evt.data["node_id"]
                
                # Find which vehicle was assigned this customer and remove it
                for v_id, v_state in self.vehicle_states.items():
                    seq = self.routes[v_id]["node_sequence"]
                    if cancel_node_id in seq[v_state["next_node_idx"]:-1]:
                        # Node is in unvisited segment of this vehicle
                        print(f"-> Node {cancel_node_id} cancelled. Removing from {v_id}'s plan.")
                        new_seq = [n for n in seq if n != cancel_node_id]
                        
                        # Recalculate route times
                        self.recalculate_route_times(v_id, new_seq)
                        break

            elif evt.event_type == "RUSH_ORDER":
                new_node = evt.data["node"]
                new_pkg = evt.data["package"]
                
                # Add node and package specifications to global database
                self.locations[new_node["id"]] = new_node
                self.packages[new_pkg["id"]] = new_pkg
                
                # Perform dynamic insertion re-optimization
                self.insert_rush_order(new_node["id"])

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
