# Graph Report - literate-octo-robot  (2026-12-16)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 31 nodes · 64 edges · 5 communities (3 shown, 2 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 1 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `17bec933`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- _check.js
- render
- renderMarks
- initSelects

## God Nodes (most connected - your core abstractions)
1. `render()` - 9 edges
2. `renderMarks()` - 9 edges
3. `currentParams()` - 8 edges
4. `clamp()` - 7 edges
5. `setOffset()` - 7 edges
6. `hex()` - 7 edges
7. `drawMap()` - 6 edges
8. `updateHex()` - 5 edges
9. `addMark()` - 5 edges
10. `currentUnknownIndex()` - 4 edges

## Surprising Connections (you probably didn't know these)
- `addMark()` --calls--> `currentParams()`  [EXTRACTED]
  Mech1989-Recoded-main/tools/mw_pics_manual_viewer/_check.js → Mech1989-Recoded-main/tools/mw_pics_manual_viewer/_check.js  _Bridges community 1 → community 2_
- `currentParams()` --calls--> `parseNum()`  [EXTRACTED]
  Mech1989-Recoded-main/tools/mw_pics_manual_viewer/_check.js → Mech1989-Recoded-main/tools/mw_pics_manual_viewer/_check.js  _Bridges community 1 → community 4_
- `initSelects()` --calls--> `hex()`  [EXTRACTED]
  Mech1989-Recoded-main/tools/mw_pics_manual_viewer/_check.js → Mech1989-Recoded-main/tools/mw_pics_manual_viewer/_check.js  _Bridges community 2 → community 4_

## Import Cycles
- None detected.

## Communities (5 total, 2 thin omitted)

### Community 0 - "_check.js"
Cohesion: 0.17
Nodes (9): data, EGA, EGA_SOURCE_TO_GAME, GAME, INDEX, KNOWN_RECORDS, marks, RAW_CANDIDATES (+1 more)

### Community 1 - "render"
Cohesion: 0.42
Nodes (9): clamp(), currentParams(), currentUnknownIndex(), getU16(), gotoUnknown(), palette(), render(), setOffset() (+1 more)

### Community 2 - "renderMarks"
Cohesion: 0.53
Nodes (6): addMark(), drawMap(), escapeHtml(), hex(), renderMarks(), storeMarks()

## Knowledge Gaps
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `render()` connect `render` to `_check.js`, `renderMarks`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Why does `currentParams()` connect `render` to `_check.js`, `renderMarks`, `initSelects`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **Why does `renderMarks()` connect `renderMarks` to `_check.js`, `render`?**
  _High betweenness centrality (0.011) - this node is a cross-community bridge._