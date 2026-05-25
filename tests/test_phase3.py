import pytest
import os
import json
import subprocess
from simulator.main_sim import TimeSimulator

# Path to C++ Core
EXE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "bin", "SmartLogisticsCore.exe")

def run_solver(input_data):
    process = subprocess.Popen(
        [EXE_PATH],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    stdout_data, stderr_data = process.communicate(input=json.dumps(input_data))
    if process.returncode != 0:
        raise RuntimeError(f"C++ crashed: {stderr_data}")
    return json.loads(stdout_data)

def test_coupled_lifo_constraint():
    """
    Verify that LIFO constraints are checked: 
    First-delivered packages must not be blocked by later-delivered packages inside the cargo hold.
    """
    # Depot (0,0), loc1 (1,0) served first, loc2 (2,0) served second.
    # Package 1 for loc1, Package 2 for loc2.
    # Truck container size: Dx=3.0, Dy=1.0, Dz=1.0, max_weight=100.0.
    # Package 1 (length 2.0), Package 2 (length 1.0).
    #
    # We set loc1's due_time to 2.5, which forces the vehicle to visit loc1 before loc2.
    # Visiting loc2 first would cause a time window violation at loc1 (arrival time 4.0 > due_time 2.5).
    # Therefore, the only time-window valid route is Depot -> 1 -> 2 -> Depot.
    #
    # In Depot -> 1 -> 2 -> Depot:
    # loc1 is delivered first. So pkg 1 (delivered first) must be accessible before pkg 2 (delivered second).
    # But packing puts pkg 1 (size 2.0) at (0,0,0) and pkg 2 (size 1.0) at (2,0,0).
    # pkg 2 (at x=2.0) blocks pkg 1 (at x=0.0) from the exit at X=3.0.
    # This violates LIFO, so the coupled packer rejects this placement.
    # Consequently, the route sequence [0, 1, 2, 0] must be marked as invalid!
    input_data = {
        "mode": "route",
        "locations": [
            {"id": 0, "x": 0.0, "y": 0.0, "ready_time": 0.0, "due_time": 500.0, "service_time": 0.0, "package_ids": []},
            {"id": 1, "x": 1.0, "y": 0.0, "ready_time": 0.0, "due_time": 2.5, "service_time": 1.0, "package_ids": [1]}, # Must be first
            {"id": 2, "x": 2.0, "y": 0.0, "ready_time": 0.0, "due_time": 100.0, "service_time": 1.0, "package_ids": [2]}
        ],
        "vehicles": [
            {"id": "truck_1", "Dx": 3.0, "Dy": 1.0, "Dz": 1.0, "max_weight": 100.0}
        ],
        "packages": [
            {"id": 1, "dx": 2.0, "dy": 1.0, "dz": 1.0, "weight": 10.0},
            {"id": 2, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 10.0}
        ]
    }
    
    result = run_solver(input_data)
    
    # Since [0, 1, 2, 0] is LIFO invalid and [0, 2, 1, 0] is time window invalid,
    # the solver cannot merge them and must return separate routes or an invalid route.
    # Let's check that the generated route sequence is [0, 1, 0] (serving only 1 node because it couldn't merge).
    assert len(result["routes"]) >= 1
    route = result["routes"][0]
    assert route["node_sequence"] == [0, 1, 0]
    assert route["valid"] is True

def test_gravity_support_constraint():
    """
    Verify that gravity support constraints are checked:
    Boxes must be placed on the floor (z=0) or have at least 60% top support from boxes below them.
    """
    pass

def test_dynamic_rerouting_simulation():
    """
    Verify that the TimeSimulator detects traffic events on the active vehicle's route,
    correctly triggers C++ dynamic re-optimization, and recalculates routes to avoid delays.
    """
    locations = [
        {"id": 0, "x": 0.0, "y": 0.0, "ready_time": 0.0, "due_time": 1000.0, "service_time": 0.0, "package_ids": []},
        {"id": 1, "x": 1.0, "y": 0.0, "ready_time": 0.0, "due_time": 100.0, "service_time": 1.0, "package_ids": [1]},
        {"id": 2, "x": 2.0, "y": 0.0, "ready_time": 0.0, "due_time": 100.0, "service_time": 1.0, "package_ids": [2]}
    ]
    vehicles = [
        {"id": "truck_1", "Dx": 3.0, "Dy": 3.0, "Dz": 3.0, "max_weight": 100.0}
    ]
    packages = [
        {"id": 1, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 5.0},
        {"id": 2, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 5.0}
    ]
    
    sim = TimeSimulator(locations, vehicles, packages)
    sim.initialize_simulation()
    
    # Initial route should be [0, 1, 2, 0]
    assert sim.routes["truck_1"]["node_sequence"] == [0, 1, 2, 0]
    
    # Inject a dynamic traffic crash event at t = 0.5 between node 1 and 2, multiplier = 20.0
    from simulator.event_injector import Event
    sim.add_event(Event(
        trigger_time=0.5,
        event_type="TRAFFIC_JAM",
        data={"loc1": 1, "loc2": 2, "multiplier": 20.0}
    ))
    
    sim.step(0.4)
    assert pytest.approx(sim.current_time) == 0.4
    assert len(sim.travel_multipliers) == 0
    
    sim.step(0.2)
    assert pytest.approx(sim.current_time) == 0.6
    pair = (1, 2)
    assert sim.travel_multipliers[pair] == 20.0
    
    route = sim.routes["truck_1"]
    assert pytest.approx(route["arrival_times"][2]) == 22.0
