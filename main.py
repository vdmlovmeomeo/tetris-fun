import pygame
import random

# Board dimensions
COLS = 10
ROWS = 20
CELL_SIZE = 30
WINDOW_WIDTH = COLS * CELL_SIZE
WINDOW_HEIGHT = ROWS * CELL_SIZE + 50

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
    new_board = [row[:] for row in board]
    lines = 0
    for r in range(ROWS - 1, -1, -1):
        if all(new_board[r][c] is not None for c in range(COLS)):
            del new_board[r]
            new_board.insert(0, [None for _ in range(COLS)])
            lines += 1
    return new_board, lines


def gravity_interval(level):
    return max(100, 800 - 70 * (level - 1))


def new_game():
    """Return a fresh game state dict."""
    return {
        'board': create_board(),
        'name': None,
        'shape': [],
        'row': 0,
        'col': COLS // 2 - 2,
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


def spawn_position(shape):
    """Spawn (col, row): shape centered on the board; row is chosen so that
    the shape's highest cell lands in the top row (nothing above row 0)."""
    min_row = min(dr for dr, dc in shape)
    max_dc = max(dc for dr, dc in shape)
    col = (COLS - 1) // 2 - max_dc // 2
    return col, -min_row


def spawn_next(state):
    """Take the next piece from the queue (refilling the bag) and spawn it.

    Returns True if the spawn is valid, False if it collides (game over).
    """
    while len(state['queue']) < 4:
        state['queue'].extend(make_random_bag())
    state['name'] = state['queue'].pop(0)
    col, row = spawn_position(PIECES[state['name']])
    state['shape'] = list(PIECES[state['name']])
    state['row'] = row
    state['col'] = col
    return is_valid_position(state['board'], state['shape'], state['row'], state['col'])


def spawn_first(state):
    """Spawn the very first piece (used by new_game / restart)."""
    while len(state['queue']) < 4:
        state['queue'].extend(make_random_bag())
    state['name'] = state['queue'].pop(0)
    col, row = spawn_position(PIECES[state['name']])
    state['shape'] = list(PIECES[state['name']])
    state['row'] = row
    state['col'] = col


def draw(screen, board):
    for r in range(ROWS):
        for c in range(COLS):
            rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            name = board[r][c]
            if name is not None:
                pygame.draw.rect(screen, PIECE_COLORS[name], rect)
                pygame.draw.rect(screen, (0, 0, 0), rect, 1)
            else:
                pygame.draw.rect(screen, (20, 20, 30), rect)
                pygame.draw.rect(screen, (45, 45, 55), rect, 1)


def draw_piece_preview(screen, name, shape, x, y, scale=CELL_SIZE // 2):
    for dr, dc in shape:
        rect = pygame.Rect(x + dc * scale, y + dr * scale, scale, scale)
        pygame.draw.rect(screen, PIECE_COLORS[name], rect)
        pygame.draw.rect(screen, (0, 0, 0), rect, 1)


def draw_side_panel(screen, state, font):
    lines = [
        f"Score: {state['score']}",
        f"Level: {state['level']}",
        f"Lines: {state['lines']}",
        "",
        "NEXT",
    ]
    y = 10
    for text in lines:
        surface = font.render(text, True, (255, 255, 255))
        screen.blit(surface, (WINDOW_WIDTH + 15, y))
        y += surface.get_height() + 4
    for name in state['queue'][:3]:
        draw_piece_preview(screen, name, PIECES[name], WINDOW_WIDTH + 15, y, scale=14)
        y += 50
    surface = font.render("C: hold", True, (180, 180, 180))
    screen.blit(surface, (WINDOW_WIDTH + 15, y))


def draw_hold(screen, state, font):
    surface = font.render("HOLD", True, (180, 180, 180))
    screen.blit(surface, (WINDOW_WIDTH + 15, WINDOW_HEIGHT + 20))
    if state['hold']:
        draw_piece_preview(screen, state['hold'], PIECES[state['hold']],
                           WINDOW_WIDTH + 15, WINDOW_HEIGHT + 45, scale=14)


def draw_current_piece(screen, name, shape, row, col):
    """Draw the active piece at full board-cell size, aligned with the grid."""
    for dr, dc in shape:
        r, c = row + dr, col + dc
        if 0 <= r < ROWS and 0 <= c < COLS:
            rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(screen, PIECE_COLORS[name], rect)
            pygame.draw.rect(screen, (0, 0, 0), rect, 1)


def draw_ghost(screen, board, shape, row, col):
    for dr, dc in shape:
        r, c = row + dr, col + dc
        if 0 <= r < ROWS and 0 <= c < COLS:
            rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(screen, (120, 120, 140), rect, 2)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH + 170, WINDOW_HEIGHT + 90))
    pygame.display.set_caption("Tetris")
    font = pygame.font.SysFont('arial', 18)

    state = new_game()
    spawn_first(state)

    clock = pygame.time.Clock()

    while True:
        dt = clock.tick(60)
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
                    if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_DOWN, pygame.K_UP):
                        action = event.key
                    elif event.key == pygame.K_c and not state['hold_used']:
                        # Swap the current piece with the held one.
                        new_name = state['hold']
                        state['hold'] = state['name']
                        if new_name is None:
                            # First hold ever: just stash the piece and
                            # spawn the next one from the queue.
                            state['hold'] = state['name']
                            if not spawn_next(state):
                                state['game_over'] = True
                        else:
                            state['name'] = new_name
                            col, row = spawn_position(PIECES[new_name])
                            state['shape'] = list(PIECES[new_name])
                            state['row'] = row
                            state['col'] = col
                        state['hold_used'] = True
                    elif event.key == pygame.K_SPACE:
                        action = 'hard_drop'

        if action is not None and not state['paused'] and not state['game_over']:
            board = state['board']
            shape, row, col = state['shape'], state['row'], state['col']
            if action == pygame.K_LEFT:
                if is_valid_position(board, shape, row, col - 1):
                    col -= 1
            elif action == pygame.K_RIGHT:
                if is_valid_position(board, shape, row, col + 1):
                    col += 1
            elif action == pygame.K_DOWN:
                new_row = move_down(board, shape, row, col)
                if new_row != row:
                    row = new_row
                    state['score'] += 1
            elif action == pygame.K_UP:
                result = rotate(board, shape, row, col)
                if result is not None:
                    shape, row, col = result
            elif action == 'hard_drop':
                # Drop instantly to the bottom, award 2 points per cell.
                while is_valid_position(board, shape, row + 1, col):
                    row += 1
                    state['score'] += 2
            state['shape'], state['row'], state['col'] = shape, row, col

        # Gravity + locking.
        if not state['paused'] and not state['game_over']:
            state['gravity_accum'] += dt
            interval = gravity_interval(state['level'])
            while state['gravity_accum'] >= interval and not state['game_over']:
                state['gravity_accum'] -= interval
                new_row = move_down(state['board'], state['shape'],
                                    state['row'], state['col'])
                if new_row != state['row']:
                    state['row'] = new_row
                else:
                    # Piece cannot fall: lock it.
                    name, shape, r, c = (state['name'], state['shape'],
                                         state['row'], state['col'])
                    lock_piece(state['board'], name, shape, r, c)
                    state['board'], lines = clear_lines(state['board'])
                    if lines > 0:
                        state['score'] += SCORE_TABLE[lines - 1]
                        state['lines'] += lines
                        state['level'] = 1 + state['lines'] // 10
                    state['hold_used'] = False
                    if not spawn_next(state):
                        state['game_over'] = True

        # Drawing.
        draw(screen, state['board'])
        if not state['game_over']:
            # Ghost: drop the current piece down from its position.
            ghost_row = state['row']
            while is_valid_position(state['board'], state['shape'],
                                    ghost_row + 1, state['col']):
                ghost_row += 1
            if ghost_row != state['row']:
                draw_ghost(screen, state['board'], state['shape'], ghost_row, state['col'])
            draw_current_piece(screen, state['name'], state['shape'],
                               state['row'], state['col'])
        else:
            surface = font.render("GAME OVER - press R to restart", True, (255, 80, 80))
            screen.blit(surface, (20, ROWS * CELL_SIZE // 2))
        draw_side_panel(screen, state, font)
        draw_hold(screen, state, font)
        if state['paused']:
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 140))
            screen.blit(overlay, (0, 0))
            surface = font.render("PAUSED - press P to resume", True, (255, 255, 255))
            screen.blit(surface, (WINDOW_WIDTH // 2 - 100, ROWS * CELL_SIZE // 2))
        pygame.display.flip()


if __name__ == '__main__':
    main()