import os
import re

class BenchmarkParser:
    @staticmethod
    def parse_solomon(file_path: str, max_customers: int = 25) -> dict:
        """
        Parses a standard Solomon VRPTW text benchmark file and converts it 
        into a dictionary matching our system's JSON data contract.
        Automatically generates packages whose weights equal node demands.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Solomon benchmark file not found at {file_path}")

        locations = []
        vehicles = []
        packages = []
        
        vehicle_capacity = 200.0
        
        with open(file_path, "r") as f:
            lines = f.readlines()
            
        # Parse capacity from VEHICLE section
        capacity_found = False
        customer_section = False
        
        for line in lines:
            line_str = line.strip()
            if not line_str:
                continue
                
            # Detect sections
            if "VEHICLE" in line_str:
                continue
            if "NUMBER" in line_str and "CAPACITY" in line_str:
                capacity_found = True
                continue
            if capacity_found:
                parts = line_str.split()
                if len(parts) >= 2:
                    vehicle_capacity = float(parts[1])
                capacity_found = False
                continue
                
            if "CUSTOMER" in line_str:
                customer_section = True
                continue
            if "CUST NO." in line_str:
                continue
                
            if customer_section:
                parts = line_str.split()
                if len(parts) >= 7:
                    node_id = int(parts[0])
                    if node_id > max_customers:
                        continue # Limit instance size for fast calculation
                        
                    x = float(parts[1])
                    y = float(parts[2])
                    demand = float(parts[3])
                    ready_t = float(parts[4])
                    due_t = float(parts[5])
                    service_t = float(parts[6])
                    
                    pkg_ids = []
                    # Generate a package if there is demand (> 0)
                    if demand > 0.0:
                        pkg_id = node_id # matching package ID to node ID
                        pkg_ids.append(pkg_id)
                        
                        # Generate package dimensions based on demand
                        # Standard box of 1x1x1 scaled by demand
                        # We can set dx = 1.0, dy = 1.0, dz = 1.0 and scale length or weight
                        packages.append({
                            "id": pkg_id,
                            "dx": 1.0,
                            "dy": 1.0,
                            "dz": 1.0,
                            "weight": demand
                        })
                        
                    locations.append({
                        "id": node_id,
                        "x": x,
                        "y": y,
                        "ready_time": ready_t,
                        "due_time": due_t,
                        "service_time": service_t,
                        "package_ids": pkg_ids
                    })

        # Generate 3 standard vehicles
        for i in range(3):
            vehicles.append({
                "id": f"truck_{i+1}",
                "Dx": 10.0, # Box capacity size
                "Dy": 10.0,
                "Dz": 10.0,
                "max_weight": vehicle_capacity
            })

        return {
            "mode": "route",
            "locations": locations,
            "vehicles": vehicles,
            "packages": packages
        }
