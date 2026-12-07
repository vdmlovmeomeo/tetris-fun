"""Tetris (pygame). Light rebuild: same game, less code."""
import pygame
import random

COLS, ROWS, CELL = 10, 20, 30
BG = (10, 10, 15)
GRAVITY = lambda lvl: max(100, 800 - 70 * (lvl - 1))
SCORE = {1: 100, 2: 300, 3: 500, 4: 800}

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
    'I': (0, 255, 255), 'O': (255, 200, 0), 'T': (150, 50, 200),
    'S': (0, 200, 80), 'Z': (230, 50, 50), 'J': (50, 80, 230), 'L': (240, 140, 0),
}


# ---- pure logic ----

def valid(board, shape, row, col):
    return all(0 <= row + dr < ROWS and 0 <= col + dc < COLS
               and board[row + dr][col + dc] is None
               for dr, dc in shape)


def rotate_cw(shape):
    return sorted((-dc, dr) for dr, dc in shape)


def clear_lines(board):
    kept = [r for r in board if not all(c is not None for c in r)]
    return [[None] * COLS for _ in range(ROWS - len(kept))] + kept, ROWS - len(kept)


def spawn_pos(shape):
    return (COLS - 1) // 2 - max(dc for _, dc in shape) // 2, -min(dr for dr, _ in shape)


def new_game():
    return dict(board=[[None] * COLS for _ in range(ROWS)], name=None, shape=[],
                row=0, col=0, score=0, level=1, lines=0, queue=[], hold=None,
                hold_used=False, paused=False, game_over=False, gravity_accum=0.0)


def refill(s):
    while len(s['queue']) < 4:
        bag = list(PIECES)
        random.shuffle(bag)
        s['queue'] += bag


def place(s, name=None):
    s['name'] = name or s['queue'].pop(0)
    s['shape'] = PIECES[s['name']]
    s['row'], s['col'] = spawn_pos(PIECES[s['name']])


def spawn_next(s):
    refill(s)
    place(s)
    return valid(s['board'], s['shape'], s['row'], s['col'])


def hold(s):
    if s['hold_used']:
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


def apply(s, action):
    sh, r, c = s['shape'], s['row'], s['col']
    b = s['board']
    if action == 'left' and valid(b, sh, r, c - 1):
        c -= 1
    elif action == 'right' and valid(b, sh, r, c + 1):
        c += 1
    elif action == 'down' and valid(b, sh, r + 1, c):
        r += 1
        s['score'] += 1
    elif action == 'up':
        rot = rotate_cw(sh)
        for dc in (0, -1, 1, -2, 2):
            if valid(b, rot, r, c + dc):
                sh, c = rot, c + dc
                break
    elif action == 'drop':
        while valid(b, sh, r + 1, c):
            r += 1
            s['score'] += 2
    s['shape'], s['row'], s['col'] = sh, r, c


def lock_spawn(s):
    for dr, dc in s['shape']:
        r, c = s['row'] + dr, s['col'] + dc
        if 0 <= r < ROWS and 0 <= c < COLS:
            s['board'][r][c] = s['name']
    s['board'], lines = clear_lines(s['board'])
    if lines:
        s['score'] += SCORE[lines]
        s['lines'] += lines
        s['level'] = 1 + s['lines'] // 10
    s['hold_used'] = False
    if not spawn_next(s):
        s['game_over'] = True


# ---- drawing ----

def cell(screen, r, c, color, ghost=False):
    rect = pygame.Rect(c * CELL, r * CELL, CELL, CELL)
    if ghost:
        pygame.draw.rect(screen, color, rect, 2)
    else:
        pygame.draw.rect(screen, color, rect)
        pygame.draw.rect(screen, BG, rect, 1)


def preview(screen, name, x, y, scale=14):
    for dr, dc in PIECES[name]:
        rect = pygame.Rect(x + dc * scale, y + dr * scale, scale, scale)
        pygame.draw.rect(screen, COLORS[name], rect)
        pygame.draw.rect(screen, BG, rect, 1)


def draw(screen, s, font):
    screen.fill(BG)  # clear every frame so text never overlaps
    for r in range(ROWS):
        for c in range(COLS):
            rect = pygame.Rect(c * CELL, r * CELL, CELL, CELL)
            pygame.draw.rect(screen, (20, 20, 30), rect)
            pygame.draw.rect(screen, (45, 45, 55), rect, 1)
            if s['board'][r][c]:
                cell(screen, r, c, COLORS[s['board'][r][c]])

    if not s['game_over']:
        gr, gc = s['row'], s['col']
        while valid(s['board'], s['shape'], gr + 1, gc):
            gr += 1
        if gr != s['row']:
            for dr, dc in s['shape']:
                cell(screen, gr + dr, gc + dc, (120, 120, 150), ghost=True)
        for dr, dc in s['shape']:
            if 0 <= s['row'] + dr < ROWS and 0 <= s['col'] + dc < COLS:
                cell(screen, s['row'] + dr, s['col'] + dc, COLORS[s['name']])
    else:
        screen.blit(font.render("GAME OVER - press R", True, (255, 80, 80)), (20, ROWS * CELL // 2))

    x = COLS * CELL + 15
    y = 10
    for text in (f"Score: {s['score']}", f"Level: {s['level']}", f"Lines: {s['lines']}", "", "NEXT"):
        surf = font.render(text, True, (255, 255, 255))
        screen.blit(surf, (x, y))
        y += surf.get_height() + 4
    for name in s['queue'][:3]:
        preview(screen, name, x, y)
        y += 55
    screen.blit(font.render("C:hold  SPACE:drop  P:pause  R:restart", True, (170, 170, 170)), (x, y + 10))

    screen.blit(font.render("HOLD", True, (170, 170, 170)), (x, ROWS * CELL + 30))
    if s['hold']:
        preview(screen, s['hold'], x, ROWS * CELL + 50)

    if s['paused']:
        ov = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 140))
        screen.blit(ov, (0, 0))
        screen.blit(font.render("PAUSED - press P", True, (255, 255, 255)), (COLS * CELL // 2 - 90, ROWS * CELL // 2))


def main():
    pygame.init()
    screen = pygame.display.set_mode((COLS * CELL + 190, ROWS * CELL + 140))
    pygame.display.set_caption("Tetris")
    font = pygame.font.SysFont('arial', 18)

    s = new_game()
    spawn_next(s)
    keys = {pygame.K_LEFT: 'left', pygame.K_RIGHT: 'right',
            pygame.K_DOWN: 'down', pygame.K_UP: 'up',
            pygame.K_SPACE: 'drop'}
    clock = pygame.time.Clock()

    while True:
        dt = min(clock.tick(60), 100)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_p:
                    s['paused'] = not s['paused']
                elif e.key == pygame.K_r:
                    s = new_game()
                    spawn_next(s)
                elif not s['paused'] and not s['game_over']:
                    if e.key == pygame.K_c:
                        hold(s)
                    elif e.key in keys:
                        apply(s, keys[e.key])

        if not s['paused'] and not s['game_over']:
            s['gravity_accum'] += dt
            while s['gravity_accum'] >= GRAVITY(s['level']) and not s['game_over']:
                s['gravity_accum'] -= GRAVITY(s['level'])
                if valid(s['board'], s['shape'], s['row'] + 1, s['col']):
                    s['row'] += 1
                else:
                    lock_spawn(s)

        draw(screen, s, font)
        pygame.display.flip()


if __name__ == '__main__':
    main()