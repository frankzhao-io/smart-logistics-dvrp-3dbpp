import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import numpy as np
import random
import os

def draw_3d_loading(loading_plan: dict, vehicle_specs: dict, save_path: str):
    """
    Renders the 3D Bin Packing Loading Plan into a 3D visualization using matplotlib.
    Saves the output as a PNG file.
    """
    fig = plt.figure(figsize=(12, 10))
    ax = fig.add_subplot(111, projection='3d')
    
    # Container dimensions
    Dx = vehicle_specs.get("Dx", 3.0)
    Dy = vehicle_specs.get("Dy", 3.0)
    Dz = vehicle_specs.get("Dz", 3.0)
    
    # Set plot limits based on container size plus some margin
    ax.set_xlim(0, Dx + 0.5)
    ax.set_ylim(0, Dy + 0.5)
    ax.set_zlim(0, Dz + 0.5)
    
    ax.set_xlabel("X (Length / Exit)")
    ax.set_ylabel("Y (Width)")
    ax.set_zlabel("Z (Height)")
    ax.set_title(f"Vehicle Loading Plan - {loading_plan.get('vehicle_id', 'Unknown')}\n"
                 f"Volume Utilization: {loading_plan.get('vol_utilization', 0.0):.2f}%, "
                 f"Weight: {loading_plan.get('weight_utilization', 0.0):.2f}%")

    # Draw Container boundaries (wireframe)
    # 12 edges of the 3D container
    r = [0, 1]
    X, Y, Z = np.meshgrid([0, Dx], [0, Dy], [0, Dz])
    # Draw the boundary wireframe manually using lines
    for x in [0, Dx]:
        for y in [0, Dy]:
            ax.plot([x, x], [y, y], [0, Dz], color='black', linestyle='--', alpha=0.5)
    for x in [0, Dx]:
        for z in [0, Dz]:
            ax.plot([x, x], [0, Dy], [z, z], color='black', linestyle='--', alpha=0.5)
    for y in [0, Dy]:
        for z in [0, Dz]:
            ax.plot([0, Dx], [y, y], [z, z], color='black', linestyle='--', alpha=0.5)

    # Plot placed packages
    placements = loading_plan.get("placements", [])
    
    # Generate distinct colors for each package
    random.seed(42) # repeatable colors
    
    for pl in placements:
        x = pl["pos"]["x"]
        y = pl["pos"]["y"]
        z = pl["pos"]["z"]
        dx = pl["dx"]
        dy = pl["dy"]
        dz = pl["dz"]
        pkg_id = pl["package_id"]
        
        # Color definition
        color = [random.random() for _ in range(3)]
        
        # Draw 3D block using bar3d
        ax.bar3d(x, y, z, dx, dy, dz, color=color, edgecolor='black', alpha=0.7)
        
        # Add text label at the center of the box
        cx = x + dx / 2.0
        cy = y + dy / 2.0
        cz = z + dz / 2.0
        ax.text(cx, cy, cz, f"ID: {pkg_id}", color='black', weight='bold',
                horizontalalignment='center', verticalalignment='center')

    # Adjust viewing perspective
    ax.view_init(elev=20, azim=45)
    
    # Ensure directory exists and save
    os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"3D packing visual saved successfully at {save_path}")
