# STL Integration Plan for mech_strike.html

## Overview
Replace procedural mech models (M, A objects) with STL models from MechWarrior_1989_All_Mechs_STL.zip while preserving:
- Animation system (Idle, Walk, Jump, Death)
- Part-based damage visualization (q indices: 0=torso, 1=head, 2=left leg, 3=right leg, 4=left arm, 5=right arm)
- Hitbox system (cy, hr)
- Mech exhibit mode (startShow/showAnim)
- Collision system (obs, blocked, collide)

## Data Structure Mapping

### Current (A object):
```javascript
A = {
  "BattleMaster": {
    h: 17.2, w: 8.4, j: 0,
    pb: [[minX, minY, minZ, maxX, maxY, maxZ], ...],  // 6 part bounds
    f: [  // frames
      {p: base64(Int16Array), c: base64(Uint8Array), q: base64(Uint8Array)},
      ...
    ]
  }
}
```

### STL Source:
- 8 mechs × (1 idle + 8 walk + 6 jump* + 5 death) frames
- *Jump only for Jenner, PhoenixHawk, ShadowHawk
- Binary STL: 80-byte header + 4-byte count + 50 bytes/triangle
- Vertices in model space, centered near origin

## Implementation Steps

### 1. Python STL → JSON Converter
Create `stl_to_js.py` that:
- Reads all STL files for each mech
- Computes bounding boxes per part (need part separation strategy)
- Generates base64-encoded vertex/index/color/part data
- Outputs JS-compatible A_new object

### 2. Part Separation Strategy
Since STL files don't have part info, use spatial partitioning based on `pb` (part bounds) from current A object:
- Part 0 (Torso): Center mass
- Part 1 (Head): Top portion
- Part 2 (Left Leg): Bottom-left
- Part 3 (Right Leg): Bottom-right  
- Part 4 (Left Arm): Mid-left
- Part 5 (Right Arm): Mid-right

For each triangle, compute centroid and assign to nearest part bound.

### 3. Animation Frame Mapping
- Idle (1 frame) → frame 0
- Walk (8 frames) → frames 1-8
- Jump (6 frames) → frames 14-19 (per existing jump logic)
- Death (5 frames) → frames 9-13 (per existing death logic)

### 4. Integration into mech_strike.html
- Backup original as `mech_strike_v11.html` to `/sdcard/Download/`
- Replace A object with new STL-based data
- Adjust scale factor (STL units vs current 0.001 scale)
- Verify mkAnim, startShow, showAnim still work
- Test with `node --check`

### 5. Validation
- All 8 mechs render in exhibit mode
- Animations cycle correctly (idle→walk→jump→death)
- Part-based damage coloring works
- Hitboxes (cy, hr) match visual bounds
- No syntax errors

## Scale Factor Analysis
Current: Int16Array * 0.001 = model units
STL: Raw float32 coordinates (e.g., BattleMaster ~17 units tall)
Target: Match A[k].h values (BattleMaster: 17.2)

Scale = A_h / STL_height ≈ 17.2 / 17.22 ≈ 1.0 (STL already in correct units!)

## Part Bounds (pb) from Current A
Need to extract pb for each mech from current A object to use for part assignment.