# Mech Strike Project - Technical Knowledge Base

## Project Overview
- **Project**: Mech Strike - 3D Mech Combat Game (HTML5/Three.js)
- **Platform**: Android Termux (Pixel 9)
- **Target**: Single-file HTML (`mech_strike_v*.html`) playable in mobile browser
- **Source Assets**: MechWarrior 1989 STL models (8 mechs × 4 motions)
- **Repository**: `literate-octo-robot`

---

## Environment & Toolchain Specifications

### Hardware/OS
- **Device**: Pixel 9 running Termux
- **Shell**: bash in Termux
- **Storage**: `/sdcard/Download/` for HTML outputs, `~/literate-octo-robot/` for source
- **STL Path**: `/sdcard/Download/MechWarrior_1989_All_Mechs_STL/<Mech>/<Motion>/*.stl`

### Critical Constraints (from CLAUDE.md)
1. **NO local LLMs (Ollama)**: Phone CPU inference causes 60s timeout + memory pressure
2. **NO direct Read/head on large HTML**: ~1MB single-line `const A=` causes token limit errors
3. **Use Python scripts (0.5s execution)** for all computation/large file processing
4. **Read Mech1989-Recoded-main PINPOINT only**: Use `graphify-out/GRAPH_REPORT.md`, `13_renderer_and_camera.md`, `ARMOR_REGION_MAPPER.md`, `research/extract/decoded_pck/`
5. **Versioned outputs**: Never overwrite - save as `mech_strike_v11.html`, `v12.html`... to `/sdcard/Download/`
6. **Pre-save validation**: Extract `<script>` blocks via Python, run `node --check` for zero syntax errors

### Python/Node.js Workflow
- Python 3 for all data processing (STL parsing, Base64 encoding, HTML patching)
- Node.js for syntax validation: `node --check` on extracted scripts
- Runtime testing: DOM/THREE stubs in Node.js to verify event listener registration

---

## Mech Strike HTML Architecture

### Three Key `<script>` Blocks
1. **Script 0**: Three.js library (CDN, ~1MB)
2. **Script 1**: `const MI=` (portraits), `const A=` (mech animation data ~1MB)
3. **Script 2**: Game logic (~36KB) - camera, rendering, input, combat, HUD

### Core Data Structures

#### `const A=` (Mech Animation Data)
```javascript
{
  "BattleMaster": {
    "h": 17.22, "w": 8.44, "j": 1,  // height, width, jump jets
    "pb": [[x0,y0,z0,x1,y1,z1], ...],  // 6 part bounding boxes [torso, head, L leg, R leg, L arm, R arm]
    "f": [  // frames
      {"p": "base64(Uint16 indices)", "c": "base64(Uint8 colors)", "q": "base64(Uint8 parts)"},
      ...
    ]
  },
  ...
}
```

#### Frame Data Encoding
- **`p`**: Triangle indices (Uint16, Base64) - 3 indices per triangle
- **`c`**: Color index per triangle (Uint8, Base64) - EGA palette 0-15
- **`q`**: Part index per triangle (Uint8, Base64) - 0=torso, 1=head, 2=L leg, 3=R leg, 4=L arm, 5=R arm
- **Vertices**: Quantized Int16 (×1000) stored separately in `v` attribute in Three.js BufferGeometry

#### Part Number Mapping
```
Game Section (PN):  RA=0, LA=1, RL=2, LL=3, RT=4, LT=5, CT=6, CR=7, HD=8
Mesh Part (q):      0=torso, 1=head, 2=left leg, 3=right leg, 4=left arm, 5=right arm
OM (minimech sync): [1,0,3,2,6,7,4,5,8]
```

### Key Variables
- `PM` - Current player mech (set in `initPlayer()` from `ORD2[mi]`)
- `PY` - Player vertical offset (jump height)
- `P` - Player position `{x, z}`
- `L` - Player body yaw
- `twist` / `pitch` - Camera aim offsets

---

## Camera & Eye Level System

### Original Implementation (v10 and earlier)
```javascript
grp.cy = a.h * 0.55  // Waist/belt height (INCORRECT)
cy = 4.2 + PY        // Fixed firing height
cam.position.set(P.x, 4.2 + PY + ..., P.z)
```

### Required Eye Level Formula (CLAUDE.md Spec)
```javascript
// Head bottom (neck base pb[1][2]) + 65% head height (capped at m.h * 0.16)
eyeY = pb[1][2] + Math.min(pb[1][3] - pb[1][2], m.h * 0.16) * 0.65
```

### Current Working Implementation (v19)
```javascript
// In mkAnim - grp.cy set per mech
grp.cy = a.h * 0.55  // Still uses waist height - NEEDS FIX

// In game logic
const cy = (A[PM]?.h || 10) * 0.55 + PY  // Firing reference
cam.position.set(P.x, (A[PM]?.h || 10) * 0.55 + PY + Math.sin(time*6)*Math.abs(spd)*.01, P.z)
```

### Laser Crosshair Convergence
- Uses `hitMech()` with raycasting from camera
- Beam origin: `mountP(w.loc)` - weapon mount point
- Must converge at screen center crosshair (`+`)

---

## Mech Models & STL Processing

### 8 Mechs (ORD2 Order)
1. Locust (20t)
2. Jenner (35t)
3. PhoenixHawk (45t)
4. ShadowHawk (55t)
5. Rifleman (60t)
6. Warhammer (70t)
7. Marauder (75t)
8. BattleMaster (85t)

### 4 Motions Each
- `01_Idle` - standing pose (frame 0 = ground contact)
- `02_Walk` - 8 frames
- `03_Jump` - 6 frames
- `04_Death` - 5 frames

### Pre-Mirrored Mechs (Need pb Swap + X Flip)
- **BattleMaster**, **PhoenixHawk**, **ShadowHawk** - Already mirrored in STL
- Fix: Swap `pb[2]↔pb[3]` (legs), `pb[4]↔pb[5]` (arms), invert X coordinates

### Ground Contact Fix (v13+)
- Find `min_y` of idle frame 0 vertices
- Apply `-min_y` offset to ALL frames + pb boxes for that mech
- Preserves relative motion heights (walk bob, jump, death fall)

---

## Damage System & Part Detachment

### Hit Points (PH Array)
```javascript
PH = [15, 15, 20, 20, 12, 12, 30, 10, 10]  // RA, LA, RL, LL, RT, LT, CT, CR, HD
```

### Section Indices
```javascript
EXT = {RA:1, LA:0, RL:3, LL:2, RT:7, LT:6, CT:4, CR:5, HD:8}
INT = {RA:1, LA:0, RL:3, LL:2, RT:6, LT:5, CT:4, HD:7}
LOC = {RA:0, LA:1, RT:4, LT:5, CT:6, HD:8}
```

### 2D6 Hit Table (Directional)
```javascript
T2D6 = [
  [4,1,1,3,7,4,6,2,0,0,8],  // Front
  [5,1,1,3,7,5,6,2,0,0,8],  // Rear
  [6,2,0,0,2,6,4,5,1,3,8],  // Left
  [7,3,1,1,3,7,4,5,0,2,8]   // Right
]
O2G = [1,0,3,2,6,7,5,4,8]  // Original→Game part mapping
```

### Part Severing Requirement (CLAUDE.md Spec #3)
When `RA/LA/RL/LL/HD` HP ≤ 0:
- **Must** remove all triangles with matching `q` value from 3D mesh
- Current: Only color tinting (`tintE()`) - triangles still rendered

### Damage Application
```javascript
function dmgE(e, d, x) {
  if (e.an && x !== undefined) {
    e.ph[i] = Math.max(0, e.ph[i] - d)
    tintE(e)  // Color change only
    // MISSING: Geometry removal when ph[i] <= 0
  }
}
```

---

## Mesh Part Separation (q Boundaries)

### Current Problem (CLAUDE.md Spec #2)
- Part `q` boundaries are imprecise
- Torso damage causes head/arm root vertices to flicker (jagged color boundary)
- Need accurate separation using PCK_TBL subpart structure

### Part Assignment Logic (v19 mkAnim)
```javascript
// Frame 0 classification → propagate to other frames via triangle matching
// q values: 0=torso, 1=head, 2=right leg, 3=left leg, 4=right arm, 5=left arm
// Then remapped to game sections via OM array
```

### Required Improvements
1. Use connected components on quantized u16 vertices
2. Accurate anatomical boundaries (PCK_TBL subparts)
3. Consistent part numbers across all frames

---

## Input/Control System

### Touch Controls
- **Left half**: Virtual joystick (movement: `sx`, `sy`)
- **Right half**: Aim drag (twist/yaw, pitch)
- **Buttons**: 
  - `◀` `▶` - Mech selection (`mi` index)
  - `出撃` - Start mission (`state='play'`)
  - `メック展示` - Showroom mode (`startShow()`)
  - `BF` - Fire (hold)
  - `BW` - Weapon cycle
  - `BJ` - Jump jets
  - `BC` - Center torso

### Critical: Event Listener Registration
- Must reach bottom of script for `addEventListener('touchstart'...)`
- Runtime errors in initialization block registration
- Validation: Node.js stub test must reach touch handlers

---

## Build & Validation Pipeline

### process_stl_to_html.py Stages
1. **Parse STL** → vertices, triangles
2. **Quantize** → Int16 (×1000)
3. **Assign parts** → `q` per triangle (using pb boxes)
4. **Base64 encode** → `p` (indices), `c` (colors), `q` (parts)
5. **Build const A=** → JSON with all mechs/frames
6. **Patch Script 2** → eye level, beam, constants
7. **Inject constants** → `HIT_TABLE_2D6`, `INITIAL_AMMO` on separate lines
8. **Write HTML** → `/sdcard/Download/mech_strike_vXX.html`
9. **Validate** → `node --check` on all 3 scripts
10. **Runtime test** → DOM/THREE stubs in Node.js

### Version History
- `v10` - Last known good baseline (CLAUDE.md)
- `v11-v13` - Early fix attempts
- `v14-v18` - Iterative fixes
- `v19` - Current working version (tap works, ground contact fixed)
- **Next: v20** - Eye level fix, q boundaries, part severing

---

## Graphify Integration

### Knowledge Graph
- Location: `~/literate-octo-robot/graphify-out/`
- Updated via: `graphify update .` (code-only mode)
- Report: `GRAPH_REPORT.md` (1900+ lines, 414 communities)
- Key communities for this project:
  - Community 6: "Battle Camera & Cockpit"
  - Community 10: "STL Analysis & Part Detection"
  - Community 20: "STL to JS Conversion Pipeline"
  - Community 21: "Mech Integration & HTML Generation"
  - Community 22: "Battle Damage Visualization"
  - Community 312/313: `diag, hud(), initPlayer(), pc(), pmini, pmOf(), startShow(), SUM()`

### MCP Server
- Configured: `graphify` at https://api.graphify.com/mcp (Streamable HTTP)
- Workspace: "workspace"
- Used for: Code queries, cross-file relationships

---

## Key Technical Decisions & Solutions

### 1. JSONDecoder().raw_decode() for const A=
- **Problem**: ~1MB single-line JSON in HTML
- **Solution**: Find `const A=` position, use `json.JSONDecoder().raw_decode()` to parse exact object boundary

### 2. Base64 Encoding Format
- **Vertices**: Int16 (×1000) → `struct.pack('<h', v)` → Base64
- **Indices**: Uint16 → `struct.pack('<H', v)` → Base64
- **Colors/Parts**: Uint8 → `bytes(arr)` → Base64

### 3. Mirror Fix for 3 Mechs
- **Affected**: BattleMaster, PhoenixHawk, ShadowHawk
- **Action**: Swap pb[2]↔pb[3], pb[4]↔pb[5]; negate X coordinates

### 4. Ground Contact (Y=0)
- **Method**: Find min_y of idle_f0 vertices per mech
- **Apply**: Subtract min_y from ALL frame vertices + pb boxes

### 5. Runtime Validation in Node.js
```javascript
// Stub THREE, window, document
// Execute script 2 from start to event listeners
// Verify zero ReferenceError/TypeError
```

### 6. Undefined Variable Fix
- **Bug**: Used `me` instead of `PM` in beam() and camera
- **Fix**: `A[PM]?.h` - PM is defined in initPlayer()

---

## Errors Encountered & Solutions

| Error | Cause | Solution |
|-------|-------|----------|
| `node --check` ES module error | `.html` extension treated as module | Extract scripts to `.js` files for check |
| `me` is not defined | Typo: `me` vs `PM` | Use `PM` (defined in initPlayer) |
| Tap handlers not registering | Runtime error in init blocks | Fix all ReferenceErrors, validate with stubs |
| Mechs buried in ground | No Y-offset for ground contact | Compute min_y per mech, shift all frames |
| Laser not converging | Fixed `cy=4.2` not mech-specific | Use `(A[PM]?.h||10)*0.55+PY` |
| Part colors jagged at boundaries | Imprecise q assignment | Connected components + PCK_TBL boundaries |
| Parts not detaching on HP=0 | Only tintE() color change | Remove triangles from BufferGeometry |

---

## Current Status (v19)

### ✅ Working
- Tap operations (◀ ▶ 出撃 メック展示)
- Ground contact (feet at y=0)
- 3 mechs mirror fix (BattleMaster, PhoenixHawk, ShadowHawk)
- Minimech HUD sync (OM array)
- 2D6 hit table + initial ammo
- Laser crosshair convergence (basic)
- Syntax validation (node --check passes)
- Runtime validation (stub test passes)

### ❌ Remaining (CLAUDE.md Spec #3)
1. **Eye Level**: Still using `h * 0.55` (waist) instead of `pb[1][2] + min(head_h, h*0.16)*0.65`
2. **q Boundaries**: Imprecise part separation → jagged damage colors
3. **Part Severing**: No geometry removal when HP=0 (only color tint)

### Next Target: `mech_strike_v20.html`
- Fix eye level formula for all 8 mechs
- Improve q boundary detection (connected components + PCK_TBL)
- Implement part detachment (remove triangles from mesh on HP=0)
- Validate and deploy

---

## Reference Files

### Project Config
- `/data/data/com.termux/files/home/literate-octo-robot/CLAUDE.md` - Auto-apply rules
- `/data/data/com.termux/files/home/.claude/CLAUDE.md` - Global instructions (graphify skill)

### Data Files
- `/data/data/com.termux/files/home/literate-octo-robot/auto_pb_data.json` - Part bounding boxes
- `/data/data/com.termux/files/home/literate-octo-robot/stl_frames_v3.json` - Processed frame data
- `/data/data/com.termux/files/home/literate-octo-robot/Mech1989-Recoded-main/research/extract/decoded_pck/` - PCK data

### Python Scripts
- `process_stl_to_html.py` - Main build script
- `stl_to_js_converter_v3.py` - STL→JSON converter
- `verify_part_assignment_v3.py` - Part assignment checker
- `analyze_mesh_parts.py` - Mesh analysis

### Graphify Output
- `/data/data/com.termux/files/home/literate-octo-robot/graphify-out/GRAPH_REPORT.md`
- `/data/data/com.termux/files/home/literate-octo-robot/graphify-out/graph.json`

---

## Commands Quick Reference

```bash
# Build & validate
python3 process_stl_to_html.py
node --check /tmp/script_check.js

# Runtime test
node test_runtime.js

# Graphify update
graphify update .

# Git commit (knowledge + graphify only)
git add docs/knowledge.md graphify-out/
git commit -m "Update knowledge base"
git push
```

---

*Last Updated: 2026-12-19 (based on v19 analysis)*
*Project: literate-octo-robot / Mech Strike*