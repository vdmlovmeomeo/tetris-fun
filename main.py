import pygame
import random

# Board dimensions
COLS = 10
ROWS = 20
CELL_SIZE = 30
SIDE_PANEL_WIDTH = 170
WINDOW_WIDTH = COLS * CELL_SIZE
WINDOW_HEIGHT = ROWS * CELL_SIZE + 50

# Timing
GRAVITY_BASE_MS = 800
GRAVITY_STEP_MS = 70
MIN_GRAVITY_MS = 100
MAX_FRAME_DT_MS = 100  # clamp dt so alt-tabbing doesn't fast-forward
SOFT_DROP_SCORE = 1
HARD_DROP_SCORE = 2

# Piece shapes: list of (dr, dc) offsets from the piece's origin
PIECES = {
    'I': [(0, 1), (1, 1), (2, 1), (3, 1)],
    'O': [(0, 0), (0, 1), (1, 0), (1, 1)],
    'T': [(0, 1), (-1, 0), (0, 0), (1, 0)],
    'S': [(0, 1), (0, 2), (1, 0), (1, 1)],
    'Z': [(0, 0), (0, 1), (1, 1), (1, 2)],
    'J': [(0, 0), (1, 0), (1, 1), (2, 1)],
    'L': [(0, 2), (1, 0), (1, 1), (2, 0)],
}

PIECE_COLORS = {
    'I': (0, 255, 255), 'O': (255, 200, 0), 'T': (150, 50, 200),
    'S': (0, 200, 80), 'Z': (230, 50, 50), 'J': (50, 80, 230), 'L': (240, 140, 0),
}

SCORE_TABLE = [100, 300, 500, 800]

LEFT, RIGHT, DOWN, UP, HARD_DROP = 'left', 'right', 'down', 'up', 'hard_drop'


# ---------------------------------------------------------------------------
# Pure game logic (no pygame)
# ---------------------------------------------------------------------------

def create_board():
    return [[None for _ in range(COLS)] for _ in range(ROWS)]


def make_random_bag():
    """Shuffled bag of all 7 pieces (standard randomizer)."""
    bag = list(PIECES)
    random.shuffle(bag)
    return bag


def rotate_shape_cw(shape):
    """Rotate a (dr, dc) shape clockwise: (dr, dc) -> (-dc, dr)."""
    return sorted([(-dc, dr) for dr, dc in shape])


def is_valid_position(board, shape, row, col):
    for dr, dc in shape:
        r, c = row + dr, col + dc
        if r < 0 or r >= ROWS or c < 0 or c >= COLS:
            return False
        if board[r][c] is not None:
            return False
    return True


def move_down(board, shape, row, col):
    if is_valid_position(board, shape, row + 1, col):
        return row + 1
    return row


def rotate(board, shape, row, col):
    """Rotate clockwise with wall kicks: try offsets 0, -1, +1, -2, +2.

    Returns (new_shape, new_row, new_col), or None if every kick fails.
    """
    rotated = rotate_shape_cw(shape)
    for dc in (0, -1, 1, -2, 2):
        if is_valid_position(board, rotated, row, col + dc):
            return rotated, row, col + dc
    return None


def lock_piece(board, name, shape, row, col):
    for dr, dc in shape:
        r, c = row + dr, col + dc
        if 0 <= r < ROWS and 0 <= c < COLS:
            board[r][c] = name


def clear_lines(board):
    """Remove every full row (handles several at once correctly) and
    shift everything above down."""
    kept = [row for row in board
            if not all(cell is not None for cell in row)]
    lines = ROWS - len(kept)
    new_board = [[None] * COLS for _ in range(lines)] + kept
    return new_board, lines


def gravity_interval(level):
    return max(MIN_GRAVITY_MS, GRAVITY_BASE_MS - GRAVITY_STEP_MS * (level - 1))


def spawn_position(shape):
    """Spawn (col, row): shape centered on the board; row is chosen so the
    shape's highest cell lands in the top row (nothing above row 0)."""
    min_row = min(dr for dr, dc in shape)
    max_dc = max(dc for dr, dc in shape)
    col = (COLS - 1) // 2 - max_dc // 2
    return col, -min_row


def new_game():
    """Return a fresh game state dict."""
    return {
        'board': create_board(),
        'name': None,
        'shape': [],
        'row': 0,
        'col': 0,
        'score': 0,
        'level': 1,
        'lines': 0,
        'queue': [],
        'hold': None,
        'hold_used': False,
        'paused': False,
        'game_over': False,
        'gravity_accum': 0.0,
    }


def refill_queue(state):
    while len(state['queue']) < 4:
        state['queue'].extend(make_random_bag())


def place_piece(state):
    """Set up the current piece at its spawn position."""
    col, row = spawn_position(PIECES[state['name']])
    state['shape'] = list(PIECES[state['name']])
    state['row'] = row
    state['col'] = col


def spawn_next(state):
    """Take the next piece from the queue and spawn it.

    Returns True if the spawn is valid, False if it collides (game over).
    """
    refill_queue(state)
    state['name'] = state['queue'].pop(0)
    place_piece(state)
    return is_valid_position(state['board'], state['shape'],
                             state['row'], state['col'])


def spawn_first(state):
    """Spawn the very first piece (used by new_game / restart)."""
    refill_queue(state)
    state['name'] = state['queue'].pop(0)
    place_piece(state)


def do_hold(state):
    """Hold key C: stash the current piece; if a piece was held, swap and
    spawn the swapped-in piece. Usable once per drop."""
    if state['hold_used']:
        return
    if state['hold'] is None:
        state['hold'] = state['name']
        if not spawn_next(state):
            state['game_over'] = True
    else:
        state['hold'], state['name'] = state['name'], state['hold']
        place_piece(state)
    state['hold_used'] = True


def apply_action(state, action):
    """Apply a keyboard action to the game state. Returns nothing;
    updates score/position in place."""
    board = state['board']
    shape, row, col = state['shape'], state['row'], state['col']
    if action == LEFT:
        if is_valid_position(board, shape, row, col - 1):
            col -= 1
    elif action == RIGHT:
        if is_valid_position(board, shape, row, col + 1):
            col += 1
    elif action == DOWN:
        new_row = move_down(board, shape, row, col)
        if new_row != row:
            row = new_row
            state['score'] += SOFT_DROP_SCORE
    elif action == UP:
        result = rotate(board, shape, row, col)
        if result is not None:
            shape, row, col = result
    elif action == HARD_DROP:
        while is_valid_position(board, shape, row + 1, col):
            row += 1
            state['score'] += HARD_DROP_SCORE
    state['shape'], state['row'], state['col'] = shape, row, col


def lock_and_spawn(state):
    """Lock the current piece, clear lines, update score/level, spawn next.
    Sets game_over if the new piece can't spawn."""
    lock_piece(state['board'], state['name'], state['shape'],
               state['row'], state['col'])
    state['board'], lines = clear_lines(state['board'])
    if lines > 0:
        state['score'] += SCORE_TABLE[lines - 1]
        state['lines'] += lines
        state['level'] = 1 + state['lines'] // 10
    state['hold_used'] = False
    if not spawn_next(state):
        state['game_over'] = True


# ---------------------------------------------------------------------------
# Drawing (pygame only)
# ---------------------------------------------------------------------------

def draw_cell(screen, row, col, name, outline=True):
    rect = pygame.Rect(col * CELL_SIZE, row * CELL_SIZE, CELL_SIZE, CELL_SIZE)
    pygame.draw.rect(screen, PIECE_COLORS[name], rect)
    if outline:
        pygame.draw.rect(screen, (0, 0, 0), rect, 1)


def draw_board(screen, board):
    for r in range(ROWS):
        for c in range(COLS):
            rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            if board[r][c] is not None:
                draw_cell(screen, r, c, board[r][c])
            else:
                pygame.draw.rect(screen, (20, 20, 30), rect)
                pygame.draw.rect(screen, (45, 45, 55), rect, 1)


def draw_piece_preview(screen, name, shape, x, y, scale=14):
    for dr, dc in shape:
        rect = pygame.Rect(x + dc * scale, y + dr * scale, scale, scale)
        pygame.draw.rect(screen, PIECE_COLORS[name], rect)
        pygame.draw.rect(screen, (0, 0, 0), rect, 1)


def draw_ghost(screen, shape, row, col):
    """Outline of where the current piece lands."""
    for dr, dc in shape:
        r, c = row + dr, col + dc
        if 0 <= r < ROWS and 0 <= c < COLS:
            rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(screen, (120, 120, 150), rect, 2)


def ghost_row_for(state):
    """Row the current piece would land at (never above its own row)."""
    board = state['board']
    shape, row, col = state['shape'], state['row'], state['col']
    while is_valid_position(board, shape, row + 1, col):
        row += 1
    return row


def draw_side_panel(screen, state, font):
    x = WINDOW_WIDTH + 15
    y = 10
    for text in (f"Score: {state['score']}",
                 f"Level: {state['level']}",
                 f"Lines: {state['lines']}",
                 "",
                 "NEXT"):
        surface = font.render(text, True, (255, 255, 255))
        screen.blit(surface, (x, y))
        y += surface.get_height() + 4
    for name in state['queue'][:3]:
        draw_piece_preview(screen, name, PIECES[name], x, y)
        y += 55
    surface = font.render("C: hold   SPACE: drop", True, (170, 170, 170))
    screen.blit(surface, (x, y + 10))


def draw_hold(screen, state, font):
    x = WINDOW_WIDTH + 15
    y = WINDOW_HEIGHT + 30
    surface = font.render("HOLD", True, (170, 170, 170))
    screen.blit(surface, (x, y))
    if state['hold']:
        draw_piece_preview(screen, state['hold'], PIECES[state['hold']], x, y + 20)


def main():
    pygame.init()
    screen = pygame.display.set_mode(
        (WINDOW_WIDTH + SIDE_PANEL_WIDTH, WINDOW_HEIGHT + 120))
    pygame.display.set_caption("Tetris")
    font = pygame.font.SysFont('arial', 18)

    state = new_game()
    spawn_first(state)

    clock = pygame.time.Clock()
    key_map = {
        pygame.K_LEFT: LEFT,
        pygame.K_RIGHT: RIGHT,
        pygame.K_DOWN: DOWN,
        pygame.K_UP: UP,
        pygame.K_SPACE: HARD_DROP,
    }

    while True:
        dt = clock.tick(60)
        if dt > MAX_FRAME_DT_MS:
            dt = MAX_FRAME_DT_MS  # ignore huge jumps (alt-tab, etc.)

        action = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    state['paused'] = not state['paused']
                elif event.key == pygame.K_r:
                    state = new_game()
                    spawn_first(state)
                elif not state['paused'] and not state['game_over']:
                    if event.key == pygame.K_c:
                        do_hold(state)
                    else:
                        action = key_map.get(event.key)

        if action is not None:
            apply_action(state, action)

        # Gravity + locking.
        if not state['paused'] and not state['game_over']:
            state['gravity_accum'] += dt
            interval = gravity_interval(state['level'])
            while (state['gravity_accum'] >= interval
                   and not state['game_over']):
                state['gravity_accum'] -= interval
                new_row = move_down(state['board'], state['shape'],
                                    state['row'], state['col'])
                if new_row != state['row']:
                    state['row'] = new_row
                else:
                    lock_and_spawn(state)

        # Drawing.
        draw_board(screen, state['board'])
        if not state['game_over']:
            # Ghost first, then the real piece on top.
            g_row = ghost_row_for(state)
            if g_row != state['row']:
                draw_ghost(screen, state['shape'], g_row, state['col'])
            for dr, dc in state['shape']:
                r, c = state['row'] + dr, state['col'] + dc
                if 0 <= r < ROWS and 0 <= c < COLS:
                    draw_cell(screen, r, c, state['name'])
        else:
            surface = font.render("GAME OVER - press R to restart",
                                  True, (255, 80, 80))
            screen.blit(surface, (20, ROWS * CELL_SIZE // 2))
        draw_side_panel(screen, state, font)
        draw_hold(screen, state, font)
        if state['paused']:
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 140))
            screen.blit(overlay, (0, 0))
            surface = font.render("PAUSED - press P to resume",
                                  True, (255, 255, 255))
            screen.blit(surface, (WINDOW_WIDTH // 2 - 100,
                                  ROWS * CELL_SIZE // 2))
        pygame.display.flip()


if __name__ == '__main__':
    main()