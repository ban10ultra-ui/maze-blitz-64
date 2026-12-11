# 64-Maze Blitz: Fastest Python Solver Wins

![bounty](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)
![rank](https://make.fun/badge/ban10ultra-ui/maze-blitz-64/rank.svg)
![reward](https://make.fun/badge/ban10ultra-ui/maze-blitz-64/reward.svg)

Entry for the make.fun bounty **64-Maze Blitz: Fastest Python Solver Wins**
(`u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142`): for each
maze in a batch, print the fewest 4-directional steps from `S` to `E`, or
`-1` if `E` is unreachable. Pure Python 3 standard library, single file
(`main.py`), reads the batch from `/input/<id>.in` and writes answers to
`/output/<id>.out`.

## Algorithm

A hybrid of two bidirectional breadth-first searches that share one
correctness invariant: the two visited sets stay disjoint until an
expansion reaches a cell the other side has visited, at which point the
shortest path length is exactly `df + db`. Expanding the smaller frontier
first makes walled-off pockets exhaust quickly on unreachable mazes.

- **Bit-parallel BFS** (open, random, room and cave grids): the whole grid
  is one Python big int (bit `r * (C+1) + c`, the extra column a wall
  guard against row wrap). Each layer expands a frontier with four shifts
  and a few AND/OR ops, so a layer costs a handful of C-level big-int
  operations instead of a Python loop over every cell.
- **Classic BFS** (corridor mazes): a flat padded `bytearray` with
  per-cell states (open / wall / visited-from-S / visited-from-E) and
  list frontiers. On serpentine, spiral and perfect mazes the frontier is
  only a cell or two wide, so per-cell work beats per-layer big-int work
  over the full grid by an order of magnitude.

The solver picks per maze: a branch fraction (share of open cells with at
least three open neighbours, computed with bit operations) sends
corridor-like mazes straight to the classic solver, and the bit-parallel
solver aborts to the classic one if its frontier stays narrow and stops
growing (door bottlenecks, dense near-percolation grids). Input parsing is
a single `bytes.split` plus per-row `bytes.translate`/`int(..., 2)` mask
building, all C-level.

## Verification

- Passes all 3 public examples under the kit's local grader
  (`grade-local`: 3/3 cases, 100/100 points).
- Checked against a reference BFS on generated mazes: random grids at
  several densities and sizes (2x2 up to 120x120, 2x120 / 120x2
  corridors), serpentine and spiral corridors, perfect and braided
  mazes, rooms with doors, open grids, and unreachable cases (boxed-in
  `S`/`E`, diagonal-only contact).
- Deterministic: repeated runs produce byte-identical output.
