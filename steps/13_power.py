"""Step 13: touch menu with a working Power page (shut down / restart / close app).
Run:  python3 steps/13_power.py     (stop the booth service first)
"""
import os, time, subprocess, pygame
os.environ.setdefault("SDL_VIDEODRIVER", "kmsdrm")

ROTATION = -90
SWAP_XY, INVERT_X, INVERT_Y = True, False, True   # from the touch test

pygame.init()
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
pygame.mouse.set_visible(False)
sw, sh = screen.get_size()
w, h = (sh, sw) if ROTATION in (90, -90) else (sw, sh)
canvas = pygame.Surface((w, h))
big, small = pygame.font.Font(None, 46), pygame.font.Font(None, 30)

BG, CARD, TEXT, ACCENT = (18, 18, 26), (44, 44, 62), (235, 235, 245), (226, 75, 74)

def present():
    screen.blit(pygame.transform.rotate(canvas, ROTATION), (0, 0))
    pygame.display.flip()

def to_canvas(sx, sy):
    if SWAP_XY:  sx, sy = sy * sw / sh, sx * sh / sw
    if INVERT_X: sx = sw - 1 - sx
    if INVERT_Y: sy = sh - 1 - sy
    if ROTATION == -90: return sy, h - 1 - sx
    if ROTATION == 90:  return w - 1 - sy, sx
    if ROTATION == 180: return w - 1 - sx, h - 1 - sy
    return sx, sy

def text(t, x, y, font=small, col=TEXT):
    img = font.render(t, True, col)
    canvas.blit(img, img.get_rect(center=(x, y)))

def button(rect, label, col=CARD):
    pygame.draw.rect(canvas, col, rect, border_radius=14)
    text(label, rect.centerx, rect.centery, big)

# ---- pages -------------------------------------------------------------
MENU = ["Take photos", "Gallery", "Settings", "Power"]
menu_rects = [pygame.Rect(20, 110 + i * 88, w - 40, 72) for i in range(len(MENU))]
back_rect = pygame.Rect(20, h - 80, w - 40, 60)

POWER = ["Shut down", "Restart", "Close app"]
power_rects = [pygame.Rect(20, 110 + i * 88, w - 40, 72) for i in range(len(POWER))]
yes_rect = pygame.Rect(20, h // 2 + 10, (w - 60) // 2, 80)
no_rect = pygame.Rect(40 + (w - 60) // 2, h // 2 + 10, (w - 60) // 2, 80)

page = "menu"      # menu, Power, confirm, or a placeholder page name
asking = None      # which power action we are confirming
running = True

def draw():
    canvas.fill(BG)
    if page == "menu":
        text("FLASHBOOTH", w // 2, 55, big, ACCENT)
        for r, label in zip(menu_rects, MENU):
            button(r, label)
    elif page == "Power":
        text("Power", w // 2, 55, big, ACCENT)
        for r, label in zip(power_rects, POWER):
            button(r, label)
        button(back_rect, "Back")
    elif page == "confirm":
        text(f"{asking}?", w // 2, h // 2 - 80, big, ACCENT)
        text("Are you sure?", w // 2, h // 2 - 35)
        button(yes_rect, "Yes", ACCENT)
        button(no_rect, "No")
    else:
        text(page, w // 2, 55, big, ACCENT)
        text("Coming in a later step", w // 2, h // 2)
        button(back_rect, "Back")
    present()

def message(*lines):
    canvas.fill(BG)
    for i, line in enumerate(lines):
        text(line, w // 2, h // 2 - 40 + i * 40, big if i == 0 else small)
    present()

def do_power(action):
    global running
    if action == "Close app":
        running = False
    elif action == "Restart":
        message("Restarting...", "Back in about a minute")
        subprocess.run(["sudo", "reboot"])
        running = False
    elif action == "Shut down":
        message("Shutting down...", "Switch off when the", "green light stops")
        subprocess.run(["sudo", "shutdown", "now"])
        running = False

def tap(x, y):
    global page, asking
    print(f"tap ({x:.0f},{y:.0f}) on {page}")
    if page == "menu":
        for r, label in zip(menu_rects, MENU):
            if r.collidepoint(x, y):
                page = label
    elif page == "Power":
        for r, label in zip(power_rects, POWER):
            if r.collidepoint(x, y):
                asking, page = label, "confirm"
        if back_rect.collidepoint(x, y):
            page = "menu"
    elif page == "confirm":
        if yes_rect.collidepoint(x, y):
            do_power(asking)
        elif no_rect.collidepoint(x, y):
            page = "Power"
    elif back_rect.collidepoint(x, y):
        page = "menu"

# ---- main loop -----------------------------------------------------------
last_tap = 0.0
draw()
while running:
    for e in pygame.event.get():
        pos = None
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
            running = False
        elif e.type == pygame.FINGERDOWN:
            pos = to_canvas(e.x * sw, e.y * sh)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            pos = to_canvas(*e.pos)
        # one touch can arrive as both a finger and a mouse event: ignore repeats
        if pos and time.monotonic() - last_tap > 0.3:
            last_tap = time.monotonic()
            tap(*pos)
            if running:
                draw()
    pygame.time.wait(20)

pygame.quit()