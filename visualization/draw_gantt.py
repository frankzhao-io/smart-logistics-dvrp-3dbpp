import folium
import os
import random

def generate_route_map(routes: list, locations: list, save_path: str):
    """
    Renders the vehicle routing paths on top of an interactive OpenStreetMap 
    using Folium. Solomon XY coordinates are mapped into Taipei offsets.
    """
    # Taipei City Center base coordinates
    BASE_LAT = 25.0330
    BASE_LON = 121.5654
    
    # Solomon coordinates mapping scale
    # 1 unit in Solomon = 0.001 degrees (~100 meters)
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

    # Distinct route colors for each vehicle
    colors = ["red", "blue", "green", "purple", "orange", "darkred", "darkblue", "darkgreen"]
    
    for idx, rt in enumerate(routes):
        v_id = rt["vehicle_id"]
        seq = rt["node_sequence"]
        
        if not seq:
            continue
            
        color = colors[idx % len(colors)]
        
        # Build coordinates list for PolyLine
        points = []
        for node_id in seq:
            node = loc_dict[node_id]
            points.append([node["lat"], node["lon"]])
            
        # Draw vehicle route path
        folium.PolyLine(
            locations=points,
            color=color,
            weight=4,
            opacity=0.85,
            tooltip=f"Route - {v_id} (Dist: {rt['total_distance']:.1f})"
        ).add_to(m)
        
        # Add micro markers along the path to show direction/sequence
        for seq_pos, node_id in enumerate(seq[1:-1], start=1):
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
