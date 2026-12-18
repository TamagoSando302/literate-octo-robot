import struct
import os
import base64
import json
import math
from collections import defaultdict

# Load AUTO pb data (keys are strings)
with open('auto_pb_data.json', 'r') as f:
    pb_data_raw = json.load(f)

# Convert string keys to int
pb_data = {}
for mech, parts in pb_data_raw.items():
    pb_data[mech] = {int(k): v for k, v in parts.items()}

STL_ROOT = '/data/data/com.termux/files/home/literate-octo-robot/stl_mechs/MechWarrior_1989_All_Mechs_STL'

MECHS = ['BattleMaster', 'Jenner', 'Locust', 'Marauder', 'PhoenixHawk', 'Rifleman', 'ShadowHawk', 'Warhammer']

def read_stl(path):
    with open(path, 'rb') as f:
        header = f.read(80)
        tri_count = struct.unpack('<I', f.read(4))[0]
        triangles = []
        for _ in range(tri_count):
            data = f.read(50)
            normal = struct.unpack('<fff', data[:12])
            v1 = struct.unpack('<fff', data[12:24])
            v2 = struct.unpack('<fff', data[24:36])
            v3 = struct.unpack('<fff', data[36:48])
            attr = struct.unpack('<H', data[48:50])[0]
            triangles.append((normal, v1, v2, v3))
        return triangles

def get_triangle_centroid(v1, v2, v3):
    return (
        (v1[0] + v2[0] + v3[0]) / 3,
        (v1[1] + v2[1] + v3[1]) / 3,
        (v1[2] + v2[2] + v3[2]) / 3
    )

def point_in_bounds(point, bounds):
    x, y, z = point
    minx, miny, minz, maxx, maxy, maxz = bounds
    return minx <= x <= maxx and miny <= y <= maxy and minz <= z <= maxz

def assign_part(centroid, pb):
    best_part = 0
    best_score = -1
    for part_idx in range(6):
        b = pb[part_idx]
        if b[0] <= centroid[0] <= b[3] and b[1] <= centroid[1] <= b[4] and b[2] <= centroid[2] <= b[5]:
            score = 1000
        else:
            cx = (b[0] + b[3]) / 2
            cy = (b[1] + b[4]) / 2
            cz = (b[2] + b[5]) / 2
            dist = (centroid[0]-cx)**2 + (centroid[1]-cy)**2 + (centroid[2]-cz)**2
            score = -dist
        if score > best_score:
            best_score = score
            best_part = part_idx
    return best_part

EGA = [
    [0,0,0], [0,0,171], [0,171,0], [0,171,171],
    [171,0,0], [171,0,171], [171,85,0], [171,171,171],
    [85,85,85], [85,85,255], [85,255,85], [85,255,255],
    [255,85,85], [255,85,255], [255,255,85], [255,255,255]
]

def encode_base64(arr, dtype='uint16'):
    if dtype == 'uint16':
        data = bytearray()
        for v in arr:
            data.extend(struct.pack('<H', v))
    elif dtype == 'uint8':
        data = bytearray(arr)
    elif dtype == 'int16':
        data = bytearray()
        for v in arr:
            data.extend(struct.pack('<h', v))
    return base64.b64encode(data).decode('ascii')

def process_mech(mech_name):
    pb = pb_data[mech_name]
    print(f"\n=== Processing {mech_name} ===")
    
    frames = {}
    
    anim_types = {
        'idle': ('01_Idle', 'idle_f', 1),
        'walk': ('02_Walk', 'walk_f', 8),
        'jump': ('03_Jump', 'jump_f', 6),
        'death': ('04_Death', 'death_f', 5)
    }
    
    for anim_name, (folder, prefix, expected_count) in anim_types.items():
        path = os.path.join(STL_ROOT, mech_name, folder)
        if not os.path.exists(path):
            print(f"  {anim_name}: folder not found")
            continue
        
        files = sorted([f for f in os.listdir(path) if f.endswith('.stl')])
        print(f"  {anim_name}: {len(files)} frames")
        
        for i, fname in enumerate(files):
            stl_path = os.path.join(path, fname)
            triangles = read_stl(stl_path)
            
            positions = []
            colors = []
            parts = []
            
            for normal, v1, v2, v3 in triangles:
                centroid = get_triangle_centroid(v1, v2, v3)
                part = assign_part(centroid, pb)
                
                for v in [v1, v2, v3]:
                    positions.extend(v)
                    color = EGA[part % 16]
                    colors.extend(color)
                    parts.append(part)
            
            vertex_count = len(positions) // 3
            indices = list(range(vertex_count))
            
            scaled_positions = [int(p * 1000) for p in positions]
            
            frame_data = {
                'p': encode_base64(scaled_positions, 'int16'),
                'c': encode_base64(colors, 'uint8'),
                'q': encode_base64(parts, 'uint8')
            }
            
            frame_key = f"{anim_name}_f{i}"
            frames[frame_key] = frame_data
    
    return frames

# Process all mechs
all_frames = {}
for mech in MECHS:
    all_frames[mech] = process_mech(mech)

# Save
with open('stl_frames_v3.json', 'w') as f:
    json.dump(all_frames, f)

print("\n=== Saved stl_frames_v3.json ===")
for mech in MECHS:
    print(f"  {mech}: {len(all_frames[mech])} frames")