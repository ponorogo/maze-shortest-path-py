[![make.fun - u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/ponorogo/maze-shortest-path-py/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/ponorogo/maze-shortest-path-py/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

# Maze Shortest Path (Python)

Reads every maze in `/input/<id>.in` (mazes separated by one empty line)
and writes one integer per maze to `/output/<id>.out`: the number of
moves in a shortest 4-directional path from `S` to `E`, or `-1` when
`E` cannot be reached.

## Algorithm

Three stages, cheapest first, all in one small `main.py` (standard
library only, `os` for the input/output file names):

1. **Monotone probe.** A depth-first search that only takes moves
   shrinking the Manhattan distance to `E`, preferring the move that
   keeps to the S–E diagonal. Any path it finds has length equal to
   the Manhattan distance, so it is optimal. A step cap
   (`4000 + 8 * manhattan`) bounds the waste when no monotone path
   exists. Open grids, lattices, rooms and low-density random mazes
   usually finish here in about a Manhattan-length walk.
2. **Bitset BFS** for larger low-density mazes (at least 6,000 cells,
   at most 30% walls) where the probe explored real ground before
   failing. The whole grid is one Python integer with an extra wall
   column to stop row wrap; one BFS level expands with four shifts
   and a mask, all in C. An iteration cap (`2 * manhattan + 1000`)
   hands long-corridor mazes to stage 3 instead of widening the whole
   grid thousands of times.
3. **Bidirectional BFS** on a wall-padded `bytearray` grid, always
   expanding the smaller frontier, neighbours unrolled. First contact
   between the two claimed balls is optimal (before the expansion the
   balls of radii `da`, `db` do not touch, so the answer exceeds
   `da + db`, and contact yields exactly `da + db + 1`). This carries
   perfect mazes, serpentines, dense walls and unreachable exits,
   where the smaller side often exhausts quickly.

Parsing is byte-level throughout: mazes are split on blank lines,
`S`/`E` are found with `bytes.find`, and the padded grid is built with
one `join`, so cold start stays close to bare Python startup.
