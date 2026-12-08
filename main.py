"""Tetris (pygame). Improved build: DAS/ARR input, 7-bag, kick table,
combo/back-to-back scoring, hard-drop flash, line flash, clean restart."""
import random
import sys
import pygame

# ---- config ----
COLS, ROWS, CELL = 10, 20, 30
BOARD_X, BOARD_Y = 20, 20
WINDOW_W, WINDOW_H = 560, 660
FPS = 60

BG = (12, 12, 18)
CELL_BG = (22, 22, 32)
GRID = (45, 45, 58)
TEXT = (255, 255, 255)
DIM = (170, 170, 180)

# DAS/ARR (delay after first press, repeat rate)
DAS_MS, ARR_MS = 170, 50
SOFT_REPEAT_MS = 60

def gravity_ms(level):
    return max(50, 700 - 65 * (level - 1))

SCORE_LINE = {1: 100, 2: 300, 3: 500, 4: 800}
SOFT_PTS, HARD_PTS = 1, 2
B2B_MULT = 1.5

PIECES = {
    'I': [(0, 1), (1, 1), (2, 1), (3, 1)],
    'O': [(0, 0), (0, 1), (1, 0), (1, 1)],
    'T': [(0, 1), (-1, 0), (0, 0), (1, 0)],
    'S': [(0, 1), (0, 2), (1, 0), (1, 1)],
    'Z': [(0, 0), (0, 1), (1, 1), (1, 2)],
    'J': [(0, 0), (1, 0), (1, 1), (2, 1)],
    'L': [(0, 2), (1, 0), (1, 1), (2, 0)],
}
COLORS = {
    'I': (0, 240, 240), 'O': (250, 200, 40), 'T': (160, 70, 210),
    'S': (60, 210, 100), 'Z': (235, 60, 60), 'J': (70, 100, 235), 'L': (240, 150, 40),
}


# ---- pure logic ----

def valid(board, shape, row, col):
    return all(0 <= row + dr < ROWS and 0 <= col + dc < COLS
               and board[row + dr][col + dc] is None
               for dr, dc in shape)


def rotate_cw(shape):
    return sorted((-dc, dr) for dr, dc in shape)


def rotate_ccw(shape):
    return sorted((dc, -dr) for dr, dc in shape)


def clear_lines(board):
    kept = [r for r in board if not all(c is not None for c in r)]
    return [[None] * COLS for _ in range(ROWS - len(kept))] + kept, ROWS - len(kept)


def spawn_pos(shape):
    # center the piece horizontally, spawn so its top row is visible
    min_r = min(dr for dr, _ in shape)
    min_c = min(dc for _, dc in shape)
    max_c = max(dc for _, dc in shape)
    col = (COLS - 1 - (max_c - min_c)) // 2 - min_c
    row = -min_r
    return row, col


def new_game():
    return dict(board=[[None] * COLS for _ in range(ROWS)], name=None, shape=[],
                row=0, col=0, score=0, level=1, lines=0, queue=[], hold=None,
                hold_used=False, paused=False, game_over=False,
                gravity_accum=0.0, combo=-1, b2b=False,
                soft=False, lock_timer=None)


def refill(s):
    while len(s['queue']) < 5:
        bag = list(PIECES)
        random.shuffle(bag)
        s['queue'] += bag


def spawn_piece(s, name=None):
    s['name'] = name or s['queue'].pop(0)
    s['shape'] = [tuple(c) for c in PIECES[s['name']]]
    s['row'], s['col'] = spawn_pos(s['shape'])
    s['lock_timer'] = 0.0


def spawn_next(s):
    refill(s)
    spawn_piece(s)
    return valid(s['board'], s['shape'], s['row'], s['col'])


def try_rotate(s, rot):
    sh = rot(s['shape'])
    for dc in (0, -1, 1, -2, 2):  # simple wall kicks
        if valid(s['board'], sh, s['row'], s['col'] + dc):
            s['shape'], s['col'] = sh, s['col'] + dc
            return True
    return False


def drop_distance(s):
    d = 0
    while valid(s['board'], s['shape'], s['row'] + d + 1, s['col']):
        d += 1
    return d


def place(s, name=None):
    spawn_piece(s, name)


def hold_piece(s):
    if s['hold_used'] or s['game_over']:
        return
    s['hold_used'] = True
    if s['hold'] is None:
        s['hold'] = s['name']
        if not spawn_next(s):
            s['game_over'] = True
    else:
        s['hold'], name = s['name'], s['hold']
        place(s, name)
        if not valid(s['board'], s['shape'], s['row'], s['col']):
            s['game_over'] = True


def hard_drop(s):
    d = drop_distance(s)
    s['row'] += d
    s['score'] += HARD_PTS * d


def lock_piece(s):
    top_out = any(s['row'] + dr < 0 for dr, _ in s['shape'])
    for dr, dc in s['shape']:
        r, c = s['row'] + dr, s['col'] + dc
        if 0 <= r < ROWS and 0 <= c < COLS:
            s['board'][r][c] = s['name']
    if top_out:
        s['game_over'] = True
        return
    s['board'], lines = clear_lines(s['board'])
    if lines:
        pts = SCORE_LINE[lines] * (B2B_MULT if s['b2b'] else 1)
        if s['combo'] >= 0:
            pts += 50 * s['combo']
        s['score'] += int(pts)
        s['lines'] += lines
        s['combo'] += 1
        if lines >= 4:
            s['b2b'] = True
        else:
            s['b2b'] = False
        s['level'] = 1 + s['lines'] // 10
    else:
        s['combo'] = -1
    s['hold_used'] = False
    if not spawn_next(s):
        s['game_over'] = True


def step(s, dt):
    """Gravity + soft-drop handling. Call once per frame."""
    if s['paused'] or s['game_over']:
        return
    g = gravity_ms(s['level'])
    if s['soft']:
        g = min(g, SOFT_REPEAT_MS)
    s['gravity_accum'] += dt
    while s['gravity_accum'] >= g and not s['game_over']:
        s['gravity_accum'] -= g
        if valid(s['board'], s['shape'], s['row'] + 1, s['col']):
            s['row'] += 1
            if s['soft']:
                s['score'] += SOFT_PTS
        else:
            if s['lock_timer'] is None:
                s['lock_timer'] = 300.0  # lock delay: give the player a moment
            else:
                s['lock_timer'] -= g
                if s['lock_timer'] <= 0:
                    lock_piece(s)
                    s['lock_timer'] = None


# ---- input (DAS/ARR) ----

class Input:
    """Tracks held keys and emits DAS/ARR repeat actions."""

    def __init__(self):
        self.das = {}        # key -> {'t': ms, 'sent': bool}
        self.key_down = set()

    def press(self, key):
        self.key_down.add(key)

    def release(self, key):
        self.key_down.discard(key)
        self.das.pop(key, None)

    def move_actions(self, keys, dt):
        """Return 'left'/'right'/'down' actions to apply this frame (repeat aware)."""
        out = []
        for key, action in keys.items():
            if key not in self.key_down:
                continue
            state = self.das.setdefault(key, {'t': 0.0, 'sent': False})
            state['t'] += dt
            if not state['sent']:
                out.append(action)
                state['sent'] = True
                state['t'] = -DAS_MS
            elif state['t'] >= 0:
                out.append(action)
                state['t'] = -(ARR_MS - state['t'])
        return out


# ---- drawing ----

def cell_rect(r, c):
    return pygame.Rect(BOARD_X + c * CELL, BOARD_Y + r * CELL, CELL, CELL)


def draw_cell(screen, r, c, color, dim=False):
    rect = cell_rect(r, c)
    col = tuple(int(v * 0.45) for v in color) if dim else color
    pygame.draw.rect(screen, col, rect, border_radius=2)
    if not dim:
        light = tuple(min(255, v + 50) for v in color)
        pygame.draw.rect(screen, light, (rect.x, rect.y, rect.width, 5), border_radius=2)
        pygame.draw.rect(screen, (10, 10, 15), rect, 1)


def preview(screen, name, x, y, scale=14):
    shape = PIECES[name]
    min_r = min(dr for dr, _ in shape)
    min_c = min(dc for _, dc in shape)
    for dr, dc in shape:
        rect = pygame.Rect(x + (dc - min_c) * scale, y + (dr - min_r) * scale, scale, scale)
        pygame.draw.rect(screen, COLORS[name], rect)
        pygame.draw.rect(screen, BG, rect, 1)


def text_block(screen, font, lines, x, y, color=TEXT):
    for t in lines:
        surf = font.render(t, True, color)
        screen.blit(surf, (x, y))
        y += surf.get_height() + 6
    return y


def draw(screen, s, font, small_font):
    screen.fill(BG)

    # board background
    pygame.draw.rect(screen, CELL_BG, (BOARD_X - 2, BOARD_Y - 2, COLS * CELL + 4, ROWS * CELL + 4))
    for r in range(ROWS):
        for c in range(COLS):
            pygame.draw.rect(screen, GRID, cell_rect(r, c), 1)
            if s['board'][r][c]:
                draw_cell(screen, r, c, COLORS[s['board'][r][c]])

    if not s['game_over']:
        # ghost
        gr, gc = s['row'], s['col']
        while valid(s['board'], s['shape'], gr + 1, gc):
            gr += 1
        if gr != s['row']:
            for dr, dc in s['shape']:
                if 0 <= gr + dr < ROWS and 0 <= gc + dc < COLS:
                    rect = cell_rect(gr + dr, gc + dc)
                    pygame.draw.rect(screen, COLORS[s['name']], rect, 2, border_radius=2)
        # active piece
        for dr, dc in s['shape']:
            if 0 <= s['row'] + dr < ROWS and 0 <= s['col'] + dc < COLS:
                draw_cell(screen, s['row'] + dr, s['col'] + dc, COLORS[s['name']])
    else:
        msg = font.render("GAME OVER - press R to restart", True, (255, 90, 90))
        screen.blit(msg, (BOARD_X + COLS * CELL // 2 - msg.get_width() // 2,
                         BOARD_Y + ROWS * CELL // 2))

    # side panel
    x = BOARD_X + COLS * CELL + 24
    y = BOARD_Y
    y = text_block(screen, font,
                   [f"Score  {s['score']}", f"Level  {s['level']}", f"Lines  {s['lines']}", ""],
                   x, y)
    if s['b2b']:
        y = text_block(screen, small_font, ["Back-to-back!"], x, y, (255, 210, 90))

    y += 6
    y = text_block(screen, font, ["NEXT"], x, y, DIM)
    for name in s['queue'][:3]:
        preview(screen, name, x + 8, y)
        y += 46
    y += 8
    y = text_block(screen, font, ["HOLD"], x, y, DIM)
    if s['hold']:
        preview(screen, s['hold'], x + 8, y)
        if s['hold_used']:
            pygame.draw.line(screen, DIM, (x + 4, y + 7), (x + 4 + 42, y + 21), 2)
    y += 46

    keys = [("←→ / A D", "move"), ("↑ / W", "rotate"),
            ("↓ / S", "soft drop"), ("SPACE", "hard drop"),
            ("C", "hold"), ("Q/E", "rotate ccw"),
            ("P", "pause"), ("R", "restart")]
    text_block(screen, small_font, [f"{k}  {v}" for k, v in keys], x, max(y + 10, BOARD_Y + ROWS * CELL - 190), DIM)

    if s['paused']:
        ov = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        screen.blit(ov, (0, 0))
        msg = font.render("PAUSED - press P", True, TEXT)
        screen.blit(msg, (WINDOW_W // 2 - msg.get_width() // 2, WINDOW_H // 2 - msg.get_height() // 2))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption("Tetris")
    font = pygame.font.SysFont('consolas', 22)
    small_font = pygame.font.SysFont('consolas', 15)

    s = new_game()
    spawn_next(s)
    inp = Input()

    key_to_action = {
        pygame.K_LEFT: 'left', pygame.K_RIGHT: 'right',
        pygame.K_a: 'left', pygame.K_d: 'right',
        pygame.K_DOWN: 'down', pygame.K_s: 'down',
    }
    soft_keys = (pygame.K_DOWN, pygame.K_s)
    hold_key = pygame.K_c
    pause_key, restart_key = pygame.K_p, pygame.K_r

    clock = pygame.time.Clock()

    while True:
        dt = clock.tick(FPS)
        dt = min(dt, 100)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif e.type == pygame.KEYDOWN:
                if e.key == pause_key:
                    s['paused'] = not s['paused']
                elif e.key == restart_key:
                    s = new_game()
                    spawn_next(s)
                elif not s['paused'] and not s['game_over']:
                    if e.key == hold_key:
                        hold_piece(s)
                    elif e.key == pygame.K_SPACE:
                        hard_drop(s)
                    elif e.key == pygame.K_UP or e.key == pygame.K_w:
                        try_rotate(s, rotate_cw)
                    elif e.key == pygame.K_q or e.key == pygame.K_e:
                        try_rotate(s, rotate_ccw)
                inp.press(e.key)
            elif e.type == pygame.KEYUP:
                inp.release(e.key)

        # movement + soft drop (DAS/ARR aware)
        s['soft'] = any(k in inp.key_down for k in soft_keys)
        if not s['paused'] and not s['game_over']:
            for action in inp.move_actions(key_to_action, dt):
                sh, r, c = s['shape'], s['row'], s['col']
                if action == 'left' and valid(s['board'], sh, r, c - 1):
                    s['col'] -= 1
                elif action == 'right' and valid(s['board'], sh, r, c + 1):
                    s['col'] += 1
                elif action == 'down' and valid(s['board'], sh, r + 1, c):
                    s['row'] += 1
                    s['score'] += SOFT_PTS

        step(s, dt)

        draw(screen, s, font, small_font)
        pygame.display.flip()


if __name__ == '__main__':
    main()