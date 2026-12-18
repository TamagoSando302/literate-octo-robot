import struct
import os
import json
import math

STL_ROOT = '/data/data/com.termux/files/home/literate-octo-robot/stl_mechs/MechWarrior_1989_All_Mechs_STL'
MECHS = ['BattleMaster', 'Jenner', 'Locust', 'Marauder', 'PhoenixHawk', 'Rifleman', 'ShadowHawk', 'Warhammer']

def get_all_vertices(mech):
    path = os.path.join(STL_ROOT, mech, '01_Idle', f'{mech}_idle_f0.stl')
    with open(path, 'rb') as f:
        header = f.read(80)
        tri_count = struct.unpack('<I', f.read(4))[0]
        vertices = []
        triangles = []
        for _ in range(tri_count):
            data = f.read(50)
            v1 = struct.unpack('<fff', data[12:24])
            v2 = struct.unpack('<fff', data[24:36])
            v3 = struct.unpack('<fff', data[36:48])
            vertices.extend([v1, v2, v3])
            triangles.append((v1, v2, v3))
        return vertices, triangles

def compute_part_bounds_auto(vertices, triangles):
    """Automatically compute part bounds using spatial clustering"""
    ys = [v[1] for v in vertices]
    min_y, max_y = min(ys), max(ys)
    height = max_y - min_y
    
    # Define Y thresholds based on mech proportions
    # Head: top 15%
    # Torso: 15% to 55%
    # Arms: 30% to 55% (mid-torso), extending in X
    # Legs: bottom 45%
    
    head_y_min = max_y - height * 0.15
    torso_y_min = max_y - height * 0.55
    leg_y_max = min_y + height * 0.45
    
    xs = [v[0] for v in vertices]
    min_x, max_x = min(xs), max(xs)
    width = max_x - min_x
    
    zs = [v[2] for v in vertices]
    min_z, max_z = min(zs), max(zs)
    depth = max_z - min_z
    
    # For each triangle, compute centroid and assign part
    part_bounds = {
        0: [float('inf'), float('inf'), float('inf'), float('-inf'), float('-inf'), float('-inf')],  # torso
        1: [float('inf'), float('inf'), float('inf'), float('-inf'), float('-inf'), float('-inf')],  # head
        2: [float('inf'), float('inf'), float('inf'), float('-inf'), float('-inf'), float('-inf')],  # left leg
        3: [float('inf'), float('inf'), float('inf'), float('-inf'), float('-inf'), float('-inf')],  # right leg
        4: [float('inf'), float('inf'), float('inf'), float('-inf'), float('-inf'), float('-inf')],  # left arm
        5: [float('inf'), float('inf'), float('inf'), float('-inf'), float('-inf'), float('-inf')],  # right arm
    }
    
    part_names = ['torso', 'head', 'left_leg', 'right_leg', 'left_arm', 'right_arm']
    
    for v1, v2, v3 in triangles:
        cx = (v1[0] + v2[0] + v3[0]) / 3
        cy = (v1[1] + v2[1] + v3[1]) / 3
        cz = (v1[2] + v2[2] + v3[2]) / 3
        
        # Determine part based on position
        part = -1
        
        if cy >= head_y_min:
            part = 1  # head
        elif cy <= leg_y_max:
            # Legs - split by X
            if cx < 0:
                part = 2  # left leg
            else:
                part = 3  # right leg
        else:
            # Torso/arms area - split by X distance from center
            if abs(cx) > width * 0.3:
                if cx < 0:
                    part = 4  # left arm
                else:
                    part = 5  # right arm
            else:
                part = 0  # torso
        
        if part >= 0:
            b = part_bounds[part]
            b[0] = min(b[0], cx)
            b[1] = min(b[1], cy)
            b[2] = min(b[2], cz)
            b[3] = max(b[3], cx)
            b[4] = max(b[4], cy)
            b[5] = max(b[5], cz)
    
    # Expand bounds slightly to ensure coverage
    for i in range(6):
        b = part_bounds[i]
        if b[0] == float('inf'):
            # Part not found, use reasonable defaults
            if i == 0:  # torso
                part_bounds[i] = [-width*0.5, min_y, -depth*0.5, width*0.5, max_y*0.5, depth*0.5]
            elif i == 1:  # head
                part_bounds[i] = [-width*0.3, max_y*0.7, -depth*0.3, width*0.3, max_y, depth*0.3]
            elif i == 2:  # left leg
                part_bounds[i] = [-width*0.5, min_y, -depth*0.5, 0, min_y+height*0.4, depth*0.5]
            elif i == 3:  # right leg
                part_bounds[i] = [0, min_y, -depth*0.5, width*0.5, min_y+height*0.4, depth*0.5]
            elif i == 4:  # left arm
                part_bounds[i] = [-width*0.8, max_y*0.3, -depth*0.5, -width*0.2, max_y*0.6, depth*0.5]
            elif i == 5:  # right arm
                part_bounds[i] = [width*0.2, max_y*0.3, -depth*0.5, width*0.8, max_y*0.6, depth*0.5]
        else:
            # Expand by 10%
            dx = (b[3] - b[0]) * 0.1
            dy = (b[4] - b[1]) * 0.1
            dz = (b[5] - b[2]) * 0.1
            b[0] -= dx; b[3] += dx
            b[1] -= dy; b[4] += dy
            b[2] -= dz; b[5] += dz
    
    return part_bounds

def assign_part_auto(centroid, part_bounds):
    """Assign triangle to part using computed bounds"""
    best_part = 0
    best_score = -1
    for part_idx in range(6):
        b = part_bounds[part_idx]
        # Score based on how well centroid fits in bounds
        if b[0] <= centroid[0] <= b[3] and b[1] <= centroid[1] <= b[4] and b[2] <= centroid[2] <= b[5]:
            # Inside bounds
            score = 1000
        else:
            # Distance to bounds center
            cx = (b[0] + b[3]) / 2
            cy = (b[1] + b[4]) / 2
            cz = (b[2] + b[5]) / 2
            dist = (centroid[0]-cx)**2 + (centroid[1]-cy)**2 + (centroid[2]-cz)**2
            score = -dist
        if score > best_score:
            best_score = score
            best_part = part_idx
    return best_part

# Test on all mechs
auto_pb = {}

for mech in MECHS:
    vertices, triangles = get_all_vertices(mech)
    part_bounds = compute_part_bounds_auto(vertices, triangles)
    auto_pb[mech] = part_bounds
    
    print(f"\n{mech} auto-detected part bounds:")
    part_names = ['torso', 'head', 'left_leg', 'right_leg', 'left_arm', 'right_arm']
    for i in range(6):
        b = part_bounds[i]
        print(f"  {part_names[i]}: [{b[0]:.2f}, {b[1]:.2f}, {b[2]:.2f}, {b[3]:.2f}, {b[4]:.2f}, {b[5]:.2f}]")
    
    # Test assignment on triangles
    from collections import Counter
    assignments = []
    for v1, v2, v3 in triangles:
        cx = (v1[0] + v2[0] + v3[0]) / 3
        cy = (v1[1] + v2[1] + v3[1]) / 3
        cz = (v1[2] + v2[2] + v3[2]) / 3
        part = assign_part_auto((cx, cy, cz), part_bounds)
        assignments.append(part)
    
    counts = Counter(assignments)
    print(f"  Triangle assignments: {dict(counts)}")

# Save auto pb
with open('auto_pb_data.json', 'w') as f:
    json.dump(auto_pb, f, indent=2)

print("\nSaved auto_pb_data.json")