import folium
import os
import random
from simulator import routing

def generate_route_map(routes: list, locations: list, save_path: str, original_routes: dict = None):
    """
    Renders the vehicle routing paths on top of an interactive OpenStreetMap 
    using Folium. Supports drawing original vs dynamic detour routes.
    Solomon XY coordinates are mapped into Taipei offsets.
    """
    # Taipei City Center base coordinates
    BASE_LAT = 25.0330
    BASE_LON = 121.5654
    
    # Solomon coordinates mapping scale
    SCALE = 0.0015
    
    # Calculate global center of mapped coordinates
    loc_dict = {loc["id"]: loc for loc in locations}
    all_lats = []
    all_lons = []
    
    for loc in locations:
        lat = BASE_LAT + loc["y"] * SCALE
        lon = BASE_LON + loc["x"] * SCALE
        loc["lat"] = lat
        loc["lon"] = lon
        all_lats.append(lat)
        all_lons.append(lon)
        
    center_lat = sum(all_lats) / len(all_lats) if all_lats else BASE_LAT
    center_lon = sum(all_lons) / len(all_lons) if all_lons else BASE_LON

    # Initialize Folium Map
    m = folium.Map(location=[center_lat, center_lon], zoom_start=14, control_scale=True)

    # Plot customer markers
    for loc in locations:
        is_depot = (loc["id"] == 0)
        color = "red" if is_depot else "blue"
        icon_type = "info-sign" if is_depot else "user"
        
        popup_html = f"""
        <b>Node ID: {loc['id']}</b><br>
        Type: {'Depot' if is_depot else 'Customer'}<br>
        Coord: ({loc['x']:.1f}, {loc['y']:.1f})<br>
        Ready Time: {loc['ready_time']}<br>
        Due Time: {loc['due_time']}<br>
        Service Time: {loc['service_time']}<br>
        Package IDs: {loc.get('package_ids', [])}
        """
        
        folium.Marker(
            location=[loc["lat"], loc["lon"]],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{'Depot' if is_depot else 'Customer'} {loc['id']}",
            icon=folium.Icon(color=color, icon=icon_type)
        ).add_to(m)

    # 1. Plot ORIGINAL (pre-event) route sequences as translucent dashed grey lines
    if original_routes:
        for v_id, orig_seq in original_routes.items():
            if not orig_seq:
                continue
            
            orig_points = []
            valid_seq = True
            for i in range(1, len(orig_seq)):
                from_node = loc_dict.get(orig_seq[i-1])
                to_node = loc_dict.get(orig_seq[i])
                if from_node and to_node:
                    leg_points = routing.get_route_geometry(from_node, to_node)
                    if not orig_points:
                        orig_points.extend(leg_points)
                    else:
                        orig_points.extend(leg_points[1:])
                else:
                    valid_seq = False
                    break
                    
            if valid_seq and len(orig_points) >= 2:
                folium.PolyLine(
                    locations=orig_points,
                    color="#A0A0A0",
                    weight=3,
                    opacity=0.6,
                    dash_array="5, 10",
                    tooltip=f"Original Route Plan - {v_id}"
                ).add_to(m)

    # 2. Plot ACTIVE dynamic (re-optimized) route sequences as solid colored lines
    colors = ["red", "blue", "green", "purple", "orange", "darkred", "darkblue", "darkgreen"]
    
    for idx, rt in enumerate(routes):
        v_id = rt["vehicle_id"]
        seq = rt["node_sequence"]
        
        if not seq:
            continue
            
        color = colors[idx % len(colors)]
        
        # Build coordinates list for PolyLine using winding road geometries
        points = []
        for i in range(1, len(seq)):
            from_node = loc_dict.get(seq[i-1])
            to_node = loc_dict.get(seq[i])
            if from_node and to_node:
                leg_points = routing.get_route_geometry(from_node, to_node)
                if not points:
                    points.extend(leg_points)
                else:
                    points.extend(leg_points[1:])
            
        if len(points) >= 2:
            folium.PolyLine(
                locations=points,
                color=color,
                weight=4,
                opacity=0.85,
                tooltip=f"Dynamic Detour Route - {v_id} (Dist: {rt['total_distance']:.1f})"
            ).add_to(m)
        
        # Add sequence bubble markers along the path
        for seq_pos, node_id in enumerate(seq[1:-1], start=1):
            if node_id in loc_dict:
                node = loc_dict[node_id]
                arr_t = rt["arrival_times"][seq_pos]
                dep_t = rt["departure_times"][seq_pos]
                
                folium.CircleMarker(
                    location=[node["lat"], node["lon"]],
                    radius=6,
                    color=color,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.6,
                    popup=f"<b>Vehicle {v_id}</b><br>Sequence Pos: {seq_pos}<br>Arrival: {arr_t:.1f}<br>Departure: {dep_t:.1f}"
                ).add_to(m)

    # Save to interactive HTML file
    os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
    m.save(save_path)
    print(f"Folium route map generated successfully at {save_path}")
