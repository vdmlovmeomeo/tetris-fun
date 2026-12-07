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


def create_board():
    return [[None for _ in range(COLS)] for _ in range(ROWS)]


def get_piece_shape(piece):
    return PIECES[piece]


def is_valid_position(board, piece, row, col):
    shape = get_piece_shape(piece)
    for dr, dc in shape:
        r, c = row + dr, col + dc
        if r < 0 or r >= ROWS or c < 0 or c >= COLS:
            return False
        if board[r][c] is not None:
            return False
    return True


def move_down(board, piece, row, col):
    new_row = row + 1
    if is_valid_position(board, piece, new_row, col):
        return new_row
    return row


def rotate(piece, board, row, col):
    shape = get_piece_shape(piece)
    # Clockwise rotation: (dr, dc) -> (-dc, dr)
    rotated_shape = [(-dc, dr) for dr, dc in reversed(shape)]
    # Wall kick: try left 1, right 1, left 2, right 2
    for dc in [0, -1, 1, -2, 2]:
        if is_valid_position(board, piece, row, col + dc):
            return row, col + dc
    return row, col


def lock_piece(board, piece, row, col):
    shape = get_piece_shape(piece)
    for dr, dc in shape:
        r, c = row + dr, col + dc
        if 0 <= r < ROWS and 0 <= c < COLS:
            board[r][c] = piece


def clear_lines(board):
    lines_cleared = 0
    new_board = [row[:] for row in board]
    for r in range(ROWS - 1, -1, -1):
        if all(new_board[r][c] is not None for c in range(COLS)):
            del new_board[r]
            new_board.insert(0, [None for _ in range(COLS)])
            lines_cleared += 1
    return new_board, lines_cleared


def draw(screen, board):
    font = pygame.font.SysFont('Arial', 20)
    for r in range(ROWS):
        for c in range(COLS):
            rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            if board[r][c] is not None:
                color = {'I': (0, 255, 0), 'O': (255, 255, 0), 'T': (128, 0, 128),
                         'S': (0, 255, 255), 'Z': (255, 0, 0), 'J': (0, 0, 255), 'L': (255, 165, 0)}
                pygame.draw.rect(screen, color[board[r][c]], rect)
            else:
                pygame.draw.rect(screen, (50, 50, 50), rect)


def draw_side_panel(screen, score, level, lines):
    font = pygame.font.SysFont('Arial', 18)
    text = f"Score: {score}  Level: {level}  Lines: {lines}"
    text_surface = font.render(text, True, (255, 255, 255))
    screen.blit(text_surface, (WINDOW_WIDTH - 150, 5))


def draw_hold(screen, hold_piece):
    font = pygame.font.SysFont('Arial', 16)
    text = f"Hold: {hold_piece if hold_piece else 'None'}"
    text_surface = font.render(text, True, (255, 255, 255))
    screen.blit(text_surface, (5, WINDOW_HEIGHT - 25))


def draw_ghost(screen, board, piece, row, col):
    ghost_color = {'I': (0, 255, 0), 'O': (255, 255, 0), 'T': (128, 0, 128),
                   'S': (0, 255, 255), 'Z': (255, 0, 0), 'J': (0, 0, 255), 'L': (255, 165, 0)}
    for dr, dc in PIECES[piece]:
        r, c = row + dr, col + dc
        if 0 <= r < ROWS and 0 <= c < COLS and board[r][c] is None:
            rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(screen, ghost_color[piece], rect, 1)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Tetris")

    board = create_board()
    current_piece = random.choice(list(PIECES.keys()))
    current_row = 0
    current_col = COLS // 2 - 1
    score = 0
    level = 1
    lines_cleared = 0

    clock = pygame.time.Clock()
    gravity_interval = max(100, 800 - 70 * (level - 1))
    gravity_counter = 0

    # Hold piece (key C, once per drop)
    hold_piece = None
    hold_used = False

    # Next 3 pieces preview
    piece_queue = list(PIECES.keys())
    random.shuffle(piece_queue)
    next_pieces = piece_queue[:3]

    running = True
    paused = False
    game_over = False

    while running:
        last_key = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    paused = not paused
                elif event.key == pygame.K_r:
                    # Restart game
                    board = create_board()
                    current_piece = random.choice(list(PIECES.keys()))
                    current_row = 0
                    current_col = COLS // 2 - 1
                    score = 0
                    level = 1
                    lines_cleared = 0
                    gravity_interval = max(100, 800 - 70 * (level - 1))
                    hold_piece = None
                    hold_used = False
                    piece_queue = list(PIECES.keys())
                    random.shuffle(piece_queue)
                    next_pieces = piece_queue[:3]
                elif event.key == pygame.K_c and not hold_used:
                    hold_piece = current_piece
                    hold_used = True

                last_key = event.key

        if not paused and not game_over:
            gravity_counter += clock.get_time()
            if gravity_counter >= gravity_interval:
                gravity_counter = 0
                current_row = move_down(board, current_piece, current_row, current_col)

            # Handle movement
            if last_key == pygame.K_LEFT:
                new_row = move_down(board, current_piece, current_row, current_col - 1)
                if new_row != current_row:
                    current_row = new_row
            elif last_key == pygame.K_RIGHT:
                new_row = move_down(board, current_piece, current_row, current_col + 1)
                if new_row != current_row:
                    current_row = new_row
            elif last_key == pygame.K_DOWN:
                new_row = move_down(board, current_piece, current_row + 1, current_col)
                if new_row != current_row:
                    current_row = new_row
                    score += 1
            elif last_key == pygame.K_UP:
                new_row, new_col = rotate(current_piece, board, current_row, current_col)
                if new_row != current_row or new_col != current_col:
                    current_row, current_col = new_row, new_col

            # Check if piece is locked (can't fall further)
            if not is_valid_position(board, current_piece, current_row + 1, current_col):
                lock_piece(board, current_piece, current_row, current_col)
                new_board, lines = clear_lines(board)
                if lines > 0:
                    score += [100, 300, 500, 800][lines - 1]
                    lines_cleared += lines
                    level = 1 + lines_cleared // 10
                    gravity_interval = max(100, 800 - 70 * (level - 1))
                else:
                    # Check game over: try to spawn new piece at top center
                    if not is_valid_position(board, current_piece, 0, current_col):
                        game_over = True
                    else:
                        # Spawn next piece
                        current_piece = random.choice(list(PIECES.keys()))
                        current_row = 0
                        current_col = COLS // 2 - 1
                        hold_piece = None
                        hold_used = False

        draw(screen, board)
        draw_side_panel(screen, score, level, lines_cleared)
        if hold_piece is not None:
            draw_hold(screen, hold_piece)
        draw_ghost(screen, board, current_piece, current_row, current_col)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == '__main__':
    main()
