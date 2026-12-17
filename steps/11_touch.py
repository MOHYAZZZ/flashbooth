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
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            sx, sy = e.pos
            cx, cy = to_canvas(sx, sy)
            dots.append((int(cx), int(cy)))
            print(f"mouse   screen=({sx},{sy})  canvas=({cx:.0f},{cy:.0f})")
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            running = False

    canvas.fill((20, 20, 30))
    # targets in the four corners and the middle
    for x, y in [(40, 40), (w - 40, 40), (40, h - 40), (w - 40, h - 40), (w // 2, h // 2)]:
        pygame.draw.circle(canvas, (90, 90, 120), (x, y), 22, 2)
    text("Touch the circles", w // 2, 90)
    text("Red dot should be", w // 2, h // 2 + 70)
    text("under your finger", w // 2, h // 2 + 100)
    pygame.draw.rect(canvas, (150, 40, 40), (w - 90, h // 2 - 200, 70, 50))
    text("EXIT", w - 55, h // 2 - 175)
    for d in dots[-20:]:
        pygame.draw.circle(canvas, (230, 50, 50), d, 8)
        if pygame.Rect(w - 90, h // 2 - 200, 70, 50).collidepoint(d):
            running = False
    present()
    pygame.time.wait(20)

pygame.quit()