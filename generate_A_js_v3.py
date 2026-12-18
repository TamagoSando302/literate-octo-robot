import json

with open('final_A_v3.json', 'r') as f:
    final_A = json.load(f)

# Generate JavaScript object
lines = ['const A={']

for mech in ['BattleMaster', 'Jenner', 'Locust', 'Marauder', 'PhoenixHawk', 'Rifleman', 'ShadowHawk', 'Warhammer']:
    data = final_A[mech]
    lines.append(f'  "{mech}":{{')
    lines.append(f'    h:{data["h"]},')
    lines.append(f'    w:{data["w"]},')
    lines.append(f'    j:{data["j"]},')
    
    # pb array - use compact format with 2 decimal places
    pb_parts = []
    for p in data['pb']:
        pb_parts.append(f"[{','.join(f'{v:.2f}' for v in p)}]")
    lines.append(f'    pb:[{",".join(pb_parts)}],')
    
    # frames
    lines.append('    f:[')
    for i, frame in enumerate(data['f']):
        lines.append('      {')
        lines.append(f'        p:"{frame["p"]}",')
        lines.append(f'        c:"{frame["c"]}",')
        lines.append(f'        q:"{frame["q"]}"')
        lines.append('      }' + (',' if i < len(data['f']) - 1 else ''))
    lines.append('    ]')
    lines.append('  },')

lines[-1] = lines[-1].rstrip(',')
lines.append('}')

js_output = '\n'.join(lines)

with open('A_new_v3.js', 'w') as f:
    f.write(js_output)

print(f'Generated A_new_v3.js ({len(js_output)} chars)')