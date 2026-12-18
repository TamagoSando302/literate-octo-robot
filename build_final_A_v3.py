import json

with open('auto_pb_data.json', 'r') as f:
    auto_pb_raw = json.load(f)

# Convert string keys to int and use as pb
auto_pb = {}
for mech, parts in auto_pb_raw.items():
    auto_pb[mech] = {int(k): v for k, v in parts.items()}

# Convert to list format [part0, part1, part2, part3, part4, part5]
pb_data = {}
for mech in ['BattleMaster', 'Jenner', 'Locust', 'Marauder', 'PhoenixHawk', 'Rifleman', 'ShadowHawk', 'Warhammer']:
    pb_data[mech] = [auto_pb[mech][i] for i in range(6)]

with open('stl_frames_v3.json', 'r') as f:
    stl_frames = json.load(f)

with open('mech_pb_data.json', 'r') as f:
    orig_pb_data = json.load(f)

MECHS = ['BattleMaster', 'Jenner', 'Locust', 'Marauder', 'PhoenixHawk', 'Rifleman', 'ShadowHawk', 'Warhammer']

final_A = {}

for mech in MECHS:
    hwj = orig_pb_data['hwj'][mech]
    frames = stl_frames[mech]
    pb = pb_data[mech]
    
    # Build frame array in correct order
    f_array = []
    
    # Frame 0: idle
    if 'idle_f0' in frames:
        f_array.append(frames['idle_f0'])
    else:
        f_array.append(frames.get('walk_f0', frames['idle_f0']))
    
    # Frames 1-8: walk
    for i in range(8):
        key = f'walk_f{i}'
        if key in frames:
            f_array.append(frames[key])
        else:
            f_array.append(frames['idle_f0'])
    
    # Frames 9-13: death
    for i in range(5):
        key = f'death_f{i}'
        if key in frames:
            f_array.append(frames[key])
        else:
            f_array.append(frames['idle_f0'])
    
    # Frames 14-19: jump
    if hwj['j'] == 1:
        for i in range(6):
            key = f'jump_f{i}'
            if key in frames:
                f_array.append(frames[key])
            else:
                f_array.append(frames['idle_f0'])
    else:
        for i in range(6):
            f_array.append(frames['idle_f0'])
    
    final_A[mech] = {
        'h': hwj['h'],
        'w': hwj['w'],
        'j': int(hwj['j']),
        'pb': pb,
        'f': f_array
    }
    
    print(f"{mech}: {len(f_array)} frames (h={hwj['h']}, w={hwj['w']}, j={hwj['j']})")

# Save final A object as JSON
with open('final_A_v3.json', 'w') as f:
    json.dump(final_A, f)

print("\nSaved final_A_v3.json")