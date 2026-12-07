
# Plan: Tetris with Python and pygame

Main file: main.py. Dependency: pygame only (pip install pygame). No other packages.
Board: 10 columns x 20 rows. Pieces: I, O, T, S, Z, J, L.
Put game logic in functions that do not depend on pygame (board, collide, rotate, lock, clear). Only the draw and event loop use pygame.

- [x] T1: Board as a 2D list. Draw the grid and locked cells. Spawn one random piece at the top center. Gravity: the piece falls one row every 800 ms.
- [x] T2: Keyboard controls: left/right move, down soft drop, up rotate clockwise. A move is rejected if it collides with a wall, the floor, or a locked cell.
- [x] T3: Lock a piece when it cannot fall. Spawn the next piece. Game over when a new piece collides at spawn.
- [x] T4: Line clear. Remove full rows, shift rows above down. Score: 1 line 100, 2 lines 300, 3 lines 500, 4 lines 800.
- [x] T5: Wall kick on rotation: if rotation collides, try shifting the piece 1 column left or right, then 2. If all fail, cancel the rotation.
- [x] T6: Hold piece (key C, once per drop) and a preview of the next 3 pieces.
- [x] T7: Level increases every 10 cleared lines. Gravity interval = max(100, 800 - 70 * (level - 1)) ms. Show score, level, and lines in a side panel.
- [x] T8: Pause (P), restart (R), and a ghost piece showing where the current piece will land.

## Rules for the agent

- Keep the code readable: separate functions for collision, rotate, lock, clear, and draw.
- Do not use any library except pygame and the standard library.
- Re-read the changed functions once, then fix obvious bugs.
- Do not rewrite working code from earlier items.
- Mark the item [x] here, then run: git add -A && git commit -m "<item name></item>"
- If an item cannot be finished, write a short reason under it and stop.
