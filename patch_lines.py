with open("convert_mech1989.py", "r", encoding="utf-8") as f:
    code = f.read()

helper_func = '''
def make_rod_mesh(p0, p1, radius=0.025):
    ux, uy, uz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
    length = (ux*ux + uy*uy + uz*uz) ** 0.5
    if length < 1e-6:
        return [], []
    dx, dy, dz = ux/length, uy/length, uz/length
    ax, ay, az = (0.0, 1.0, 0.0) if abs(dy) < 0.9 else (1.0, 0.0, 0.0)
    vx, vy, vz = dy*az - dz*ay, dz*ax - dx*az, dx*ay - dy*ax
    vl = (vx*vx + vy*vy + vz*vz) ** 0.5
    vx, vy, vz = (vx/vl)*radius, (vy/vl)*radius, (vz/vl)*radius
    wx, wy, wz = (dy*vz - dz*vy), (dz*vx - dx*vz), (dx*vy - dy*vx)
    offs = [
        ( vx+wx,  vy+wy,  vz+wz),
        (-vx+wx, -vy+wy, -vz+wz),
        (-vx-wx, -vy-wy, -vz-wz),
        ( vx-wx,  vy-wy,  vz-wz),
    ]
    verts = [[p0[0]+ox, p0[1]+oy, p0[2]+oz] for ox, oy, oz in offs] + \\
            [[p1[0]+ox, p1[1]+oy, p1[2]+oz] for ox, oy, oz in offs]
    quads = [, [4, 5, 6, 7],
, [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]
    ]
    return verts, quads
'''

if "def make_rod_mesh" not in code:
    code = code.replace("def calc_normal", helper_func + "\ndef calc_normal")

old_parse = '''                        if opcode != 0x80 and len(valid) >= 3:
                            faces.append((valid, rgb))'''

new_parse = '''                        if (opcode == 0x80 or len(valid) == 2) and len(valid) >= 2:
                            for li in range(len(valid) - 1):
                                r_verts, r_quads = make_rod_mesh(vertices[valid[li]], vertices[valid[li+1]], 0.025)
                                base_idx = len(vertices)
                                vertices.extend(r_verts)
                                for q_face in r_quads:
                                    faces.append(([base_idx + qi for qi in q_face], rgb))
                        elif opcode != 0x80 and len(valid) >= 3:
                            faces.append((valid, rgb))'''

code = code.replace(old_parse, new_parse)

with open("convert_mech1989.py", "w", encoding="utf-8") as f:
    f.write(code)
print("convert_mech1989.py にアンテナ・棒パーツの立体化パッチを適用しました！")
