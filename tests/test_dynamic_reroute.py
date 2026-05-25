import pytest
import os
import json
import time
from simulator.main_sim import TimeSimulator
from simulator.event_injector import Event

def test_dynamic_reroute_events():
    """
    Integration test for all three dynamic event types:
    1. ORDER_CANCEL: Node is skipped, path shortened.
    2. TRAFFIC_JAM: Re-routing is triggered, updates time windows.
    3. RUSH_ORDER: Node and package dynamically inserted into best route.
    """
    locations = [
        {"id": 0, "x": 0.0, "y": 0.0, "ready_time": 0.0, "due_time": 1000.0, "service_time": 0.0, "package_ids": []},
        {"id": 1, "x": 10.0, "y": 0.0, "ready_time": 0.0, "due_time": 100.0, "service_time": 10.0, "package_ids": [101]},
        {"id": 2, "x": 20.0, "y": 0.0, "ready_time": 0.0, "due_time": 150.0, "service_time": 10.0, "package_ids": [102]}
    ]
    vehicles = [
        {"id": "truck_1", "Dx": 3.0, "Dy": 3.0, "Dz": 3.0, "max_weight": 100.0},
        {"id": "truck_2", "Dx": 3.0, "Dy": 3.0, "Dz": 3.0, "max_weight": 100.0}
    ]
    packages = [
        {"id": 101, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 10.0},
        {"id": 102, "dx": 1.0, "dy": 1.0, "dz": 1.0, "weight": 10.0}
    ]
    
    # --- 1. Test ORDER_CANCEL Event ---
    sim_cancel = TimeSimulator(locations, vehicles, packages)
    sim_cancel.initialize_simulation()
    
    assert sim_cancel.routes["truck_1"]["node_sequence"] == [0, 1, 2, 0]
    
    # Cancel node 2 at t=5.0
    cancel_evt = Event(trigger_time=5.0, event_type="ORDER_CANCEL", data={"node_id": 2})
    sim_cancel.add_event(cancel_evt)
    
    sim_cancel.step(6.0) # t=6.0
    # Node 2 should be cancelled and removed from the active path
    assert sim_cancel.routes["truck_1"]["node_sequence"] == [0, 1, 0]
    
    # --- 2. Test TRAFFIC_JAM Event & Re-optimization Speed ---
    sim_jam = TimeSimulator(locations, vehicles, packages)
    sim_jam.initialize_simulation()
    
    # Traffic jam between 1 and 2 at t=5.0
    jam_evt = Event(trigger_time=5.0, event_type="TRAFFIC_JAM", data={"loc1": 1, "loc2": 2, "multiplier": 50.0})
    sim_jam.add_event(jam_evt)
    
    start_time = time.perf_counter()
    sim_jam.step(6.0) # t=6.0 -> triggers ALNS re-optimization
    end_time = time.perf_counter()
    
    elapsed_ms = (end_time - start_time) * 1000.0
    print(f"Dynamic re-optimization elapsed: {elapsed_ms:.2f} ms")
    
    # Re-optimization should complete well under 50ms (typically under 10ms in C++)
    assert elapsed_ms < 50.0
    
    # Travel time multiplier is loaded
    pair = (1, 2)
    assert sim_jam.travel_multipliers[pair] == 50.0
    # New arrival time at Node 2 reflects the massive traffic jam
    # Departure from 1 is at 20.0 (arr 10.0 + serv 10.0).
    # Mapped distance is 10.0. Under 50x multiplier, travel time is 500.0.
    # Total arrival at 2 is 20.0 + 500.0 = 520.0.
    assert pytest.approx(sim_jam.routes["truck_1"]["arrival_times"][2]) == 520.0

    # --- 3. Test RUSH_ORDER Dynamic Insertion ---
    sim_rush = TimeSimulator(locations, vehicles, packages)
    sim_rush.initialize_simulation()
    
    # Rush order at t=5.0
    rush_node = {
        "id": 3,
        "x": 5.0,
        "y": 5.0,
        "ready_time": 0.0,
        "due_time": 200.0,
        "service_time": 5.0,
        "package_ids": [103]
    }
    rush_pkg = {
        "id": 103,
        "dx": 1.0,
        "dy": 1.0,
        "dz": 1.0,
        "weight": 5.0
    }
    
    rush_evt = Event(trigger_time=5.0, event_type="RUSH_ORDER", data={"node": rush_node, "package": rush_pkg})
    sim_rush.add_event(rush_evt)
    
    sim_rush.step(6.0) # t=6.0
    
    # Rush customer Node 3 should be successfully inserted into the sequence
    route_seq = sim_rush.routes["truck_1"]["node_sequence"]
    assert 3 in route_seq
    assert route_seq[0] == 0
    assert route_seq[-1] == 0
