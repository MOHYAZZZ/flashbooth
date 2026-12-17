import os, pygame
os.environ.setdefault("SDL_VIDEODRIVER", "kmsdrm")

ROTATION = -90      # same number as your other files

# If the dot does not land under your finger, change these one at a time:
SWAP_XY  = False    # touch moves the dot sideways when you move up/down
INVERT_X = False    # dot moves left when your finger moves right
INVERT_Y = False    # dot moves up when your finger moves down

pygame.init()
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
pygame.mouse.set_visible(False)
sw, sh = screen.get_size()
w, h = (sh, sw) if ROTATION in (90, -90) else (sw, sh)
canvas = pygame.Surface((w, h))
font = pygame.font.Font(None, 34)

def present():
    screen.blit(pygame.transform.rotate(canvas, ROTATION), (0, 0))
    pygame.display.flip()

def to_canvas(sx, sy):
    """Screen position (as the display sees it) -> position on our rotated canvas."""
    if SWAP_XY:
        sx, sy = sy * sw / sh, sx * sh / sw
    if INVERT_X:
        sx = sw - 1 - sx
    if INVERT_Y:
        sy = sh - 1 - sy
    if ROTATION == -90:
        return sy, h - 1 - sx
    if ROTATION == 90:
        return w - 1 - sy, sx
    if ROTATION == 180:
        return w - 1 - sx, h - 1 - sy
    return sx, sy

def text(t, x, y, col=(255, 255, 255)):
    img = font.render(t, True, col)
    canvas.blit(img, img.get_rect(center=(x, y)))

def targets():
    return [(40, 40), (w - 40, 40), (40, h - 40), (w - 40, h - 40), (w // 2, h // 2)]

EXIT = pygame.Rect(w // 2 - 40, h - 75, 80, 50)

def report(cx, cy):
    """Say in the terminal which numbered circle the touch landed nearest."""
    d2 = [((cx - x) ** 2 + (cy - y) ** 2, n) for n, (x, y) in enumerate(targets(), 1)]
    dist, n = min(d2)
    print(f"   -> red dot landed nearest circle {n} ({dist ** 0.5:.0f} px away)")

dots = []
running = True
while running:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False
        elif e.type == pygame.FINGERDOWN:
            sx, sy = e.x * sw, e.y * sh
            cx, cy = to_canvas(sx, sy)
            dots.append((int(cx), int(cy)))
            print(f"finger  screen=({sx:.0f},{sy:.0f})  canvas=({cx:.0f},{cy:.0f})")
            report(cx, cy)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            sx, sy = e.pos
            cx, cy = to_canvas(sx, sy)
            dots.append((int(cx), int(cy)))
            print(f"mouse   screen=({sx},{sy})  canvas=({cx:.0f},{cy:.0f})")
            report(cx, cy)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            running = False

    canvas.fill((20, 20, 30))
    # numbered targets: 1 top-left, 2 top-right, 3 bottom-left, 4 bottom-right, 5 middle
    for n, (x, y) in enumerate(targets(), 1):
        pygame.draw.circle(canvas, (90, 90, 120), (x, y), 22, 2)
        text(str(n), x, y, (200, 200, 230))
    text("Touch the circles", w // 2, 100)
    text("Red dot should be", w // 2, h // 2 + 70)
    text("under your finger", w // 2, h // 2 + 100)
    pygame.draw.rect(canvas, (150, 40, 40), EXIT)
    text("EXIT", EXIT.centerx, EXIT.centery)
    for d in dots[-5:]:
        pygame.draw.circle(canvas, (230, 50, 50), d, 8)
    if dots and EXIT.collidepoint(dots[-1]):
        running = False
    present()
    pygame.time.wait(20)

pygame.quit()