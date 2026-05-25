import math
from .bridge import run_cpp_solver

class EventQueue:
    def __init__(self):
        self.events = []

    def add_event(self, time: float, event_type: str, data: dict):
        self.events.append({"time": time, "type": event_type, "data": data})
        # Sort events by time
        self.events.sort(key=lambda x: x["time"])

    def pop_due_events(self, current_time: float):
        due = [e for e in self.events if e["time"] <= current_time]
        self.events = [e for e in self.events if e["time"] > current_time]
        return due


class TimeSimulator:
    def __init__(self, locations: list, vehicles: list, packages: list):
        self.locations = {loc["id"]: loc for loc in locations}
        self.vehicles = {v["id"]: v for v in vehicles}
        self.packages = {pkg["id"]: pkg for pkg in packages}
        
        self.current_time = 0.0
        self.event_queue = EventQueue()
        self.routes = {} # vehicle_id -> route dict
        self.vehicle_states = {} # vehicle_id -> state dict

        # Store travel multiplier overrides: (node1, node2) -> multiplier
        self.travel_multipliers = {}

    def get_travel_time(self, from_id: int, to_id: int) -> float:
        loc1 = self.locations[from_id]
        loc2 = self.locations[to_id]
        dx = loc1["x"] - loc2["x"]
        dy = loc1["y"] - loc2["y"]
        base_dist = math.sqrt(dx * dx + dy * dy)
        
        # Check multiplier (undirected check)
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
            
            # Setup state tracker
            self.vehicle_states[v_id] = {
                "vehicle_id": v_id,
                "current_node_idx": 0,    # Index in node_sequence
                "current_node": seq[0],   # Actual node ID (usually 0)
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
        from its current node or coordinates, taking into account new multipliers.
        """
        v_state = self.vehicle_states[affected_vehicle_id]
        curr_seq = self.routes[affected_vehicle_id]["node_sequence"]
        
        # Remaining unvisited customer nodes in the sequence
        unvisited_customers = []
        for i in range(v_state["next_node_idx"], len(curr_seq) - 1): # Exclude final depot (0)
            node_id = curr_seq[i]
            if node_id != 0:
                unvisited_customers.append(node_id)
                
        if not unvisited_customers:
            return # No remaining customers to re-route

        # Construct virtual depot at the current vehicle position/node
        current_loc_id = v_state["current_node"]
        virtual_depot = {
            "id": 0, # C++ solver expects 0 as depot
            "x": self.locations[current_loc_id]["x"],
            "y": self.locations[current_loc_id]["y"],
            "ready_time": self.current_time,
            "due_time": 10000.0,
            "service_time": 0.0,
            "package_ids": []
        }

        # Build subproblem customer list (offset locations to keep them distinct)
        sub_locations = [virtual_depot]
        sub_packages = []
        
        for cust_id in unvisited_customers:
            sub_locations.append(self.locations[cust_id])
            for pkg_id in self.locations[cust_id]["package_ids"]:
                sub_packages.append(self.packages[pkg_id])

        # Prepare subproblem input
        # We must supply travel times based on the current multipliers.
        # Since the C++ solver computes Euclidean distances by coordinates,
        # we can temporarily offset coordinates to simulate traffic, or simply 
        # let the C++ solver run. In our coupled solver, we can adjust unvisited node coordinates 
        # in sub_locations if needed, or if it is simple Euclidean, we just pass the remaining nodes.
        # To reflect the traffic multiplier on coordinates, we can simply scale the distance.
        # For simplicity in this local test, we can move the coordinates of the blocked node 
        # further away from the depot in the subproblem, so that the solver selects the alternate route!
        # E.g. If node A is blocked, we can temporarily increase its distance in sub_locations by moving it.
        # Let's check: if travel multiplier is > 1.0, we offset coordinates to match the travel distance.
        # Let's adjust coordinates in subproblem to reflect multipliers:
        for loc in sub_locations:
            if loc["id"] != 0:
                # scale coordinate distance from depot
                dist_x = loc["x"] - virtual_depot["x"]
                dist_y = loc["y"] - virtual_depot["y"]
                pair = (min(0, loc["id"]), max(0, loc["id"])) # between virtual depot and customer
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
                new_sub_seq = new_sub_route["node_sequence"] # e.g. [0, 3, 2, 0]
                
                # Re-map virtual sequence back to global sequence
                # sequence index 0 maps to current_loc_id
                # sequence index k maps to unvisited_customers[k-1] (actually they correspond to sub_locations IDs)
                new_global_seq = curr_seq[:v_state["next_node_idx"]]
                for sub_node_id in new_sub_seq[1:-1]:
                    new_global_seq.append(sub_node_id)
                new_global_seq.append(0) # ending depot
                
                # Re-evaluate global route times with updated travel times
                self.recalculate_route_times(affected_vehicle_id, new_global_seq)
        except Exception as e:
            print(f"Re-optimization warning: {e}")

    def recalculate_route_times(self, vehicle_id: str, sequence: list):
        """Recalculates route arrival/departure times including traffic multipliers."""
        v_state = self.vehicle_states[vehicle_id]
        
        arrival_times = [0.0] * len(sequence)
        departure_times = [0.0] * len(sequence)
        
        # We retain timing up to current completed visits
        for i in range(v_state["next_node_idx"]):
            arrival_times[i] = self.routes[vehicle_id]["arrival_times"][i]
            departure_times[i] = self.routes[vehicle_id]["departure_times"][i]

        curr_time = departure_times[v_state["current_node_idx"]]
        
        for i in range(v_state["next_node_idx"], len(sequence)):
            prev = sequence[i - 1]
            curr = sequence[i]
            travel_t = self.get_travel_time(prev, curr)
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
        v_state["arrival_time_at_next"] = arrival_times[v_state["next_node_idx"]]

    def step(self, dt: float):
        """Advances the simulation by dt seconds."""
        self.current_time += dt
        
        # 1. Process dynamic events due at this step
        due_events = self.event_queue.pop_due_events(self.current_time)
        for evt in due_events:
            if evt["type"] == "traffic_crash":
                loc1 = evt["data"]["loc1"]
                loc2 = evt["data"]["loc2"]
                mult = evt["data"]["multiplier"]
                
                # Apply traffic multiplier
                pair = (min(loc1, loc2), max(loc1, loc2))
                self.travel_multipliers[pair] = mult
                
                # Trigger re-optimization for active trucks whose future path is affected
                for v_id, v_state in self.vehicle_states.items():
                    seq = self.routes[v_id]["node_sequence"]
                    # If vehicle is traveling to or will travel to this edge, trigger re-route
                    is_affected = False
                    for idx in range(v_state["current_node_idx"], len(seq) - 1):
                        e1 = seq[idx]
                        e2 = seq[idx+1]
                        if (min(e1, e2), max(e1, e2)) == pair:
                            is_affected = True
                            break
                    if is_affected:
                        self.trigger_reoptimization(v_id)

        # 2. Advance vehicles
        for v_id, v_state in self.vehicle_states.items():
            if v_state["status"] == "idle":
                continue
                
            seq = self.routes[v_id]["node_sequence"]
            
            if v_state["status"] == "moving":
                if self.current_time >= v_state["arrival_time_at_next"]:
                    # Arrived at next node!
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
                        # Recalculate arrival time at next to account for any new delays on this leg
                        prev = seq[v_state["current_node_idx"]]
                        curr = seq[v_state["next_node_idx"]]
                        travel_t = self.get_travel_time(prev, curr)
                        v_state["arrival_time_at_next"] = self.current_time + travel_t
                    else:
                        v_state["status"] = "idle"
