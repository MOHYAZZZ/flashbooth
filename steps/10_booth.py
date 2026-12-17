import os, sys, time, threading, subprocess, pygame
os.environ.setdefault("SDL_VIDEODRIVER", "kmsdrm")
os.environ["LIBCAMERA_LOG_LEVELS"] = "*:ERROR"
from picamera2 import Picamera2
from PIL import Image, ImageOps, ImageDraw, ImageFont
from gpiozero import Button, LED

ROTATION = -90          # same number as your other files
SHOTS = 3               # photos per strip
STRIP_W, STRIP_H = 600, 1800   # 2x6 inch at 300 dpi
MARGIN = 30             # white border between photos (pixels)
FOOTER = 180            # space at the bottom for text
TITLE = "FLASHBOOTH"    # text printed on the strip
HOLD_TO_SHUTDOWN = 5    # seconds to hold the button to shut the Pi down

# --- screen ---
pygame.init()
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
pygame.mouse.set_visible(False)
sw, sh = screen.get_size()
w, h = (sh, sw) if ROTATION in (90, -90) else (sw, sh)
canvas = pygame.Surface((w, h))
big = pygame.font.Font(None, min(w, h))
small = pygame.font.Font(None, 40)

# --- camera ---
cam = Picamera2()
preview_cfg = cam.create_preview_configuration(main={"size": (1280, 720), "format": "RGB888"})
still_cfg = cam.create_still_configuration(main={"size": (2304, 1296)})
cam.configure(preview_cfg)
cam.start()
os.makedirs("captures", exist_ok=True)
os.makedirs("strips", exist_ok=True)

# --- Enter in the SSH window also works as the button ---
pressed, quitting, shutdown_req = threading.Event(), threading.Event(), threading.Event()
def keyboard():
    while True:
        if input("Enter = start strip, q = quit: ").strip().lower() == "q":
            quitting.set()
            return
        pressed.set()
if sys.stdin.isatty():   # only when run from SSH, not at boot
    threading.Thread(target=keyboard, daemon=True).start()

# --- arcade button and its light ---
# Short press (let go before 5 s) = start a strip. Hold 5 s = shut down.
button = Button(16, hold_time=HOLD_TO_SHUTDOWN)   # pin 36, other side to GND (pin 34)
light = LED(26)              # pin 37, light - to GND (pin 39)
was_held = False

def on_held():
    global was_held
    was_held = True
    shutdown_req.set()

def on_released():
    global was_held
    if was_held:             # this release ends a long hold, not a photo press
        was_held = False
        return
    pressed.set()

button.when_held = on_held
button.when_released = on_released
light.on()                   # on = ready

# --- drawing helpers ---
def present():
    screen.blit(pygame.transform.rotate(canvas, ROTATION), (0, 0))
    pygame.display.flip()

def draw_preview():
    frame = cam.capture_array()
    fh, fw = frame.shape[:2]
    img = pygame.image.frombuffer(frame.tobytes(), (fw, fh), "BGR")
    img = pygame.transform.flip(img, True, False)   # mirror, like a selfie
    s = max(w / fw, h / fh)
    if s != 1:
        img = pygame.transform.scale(img, (int(fw * s), int(fh * s)))
    canvas.blit(img, img.get_rect(center=(w // 2, h // 2)))

def overlay(text, font, y=None):
    y = h // 2 if y is None else y
    shadow = font.render(text, True, (0, 0, 0))
    img = font.render(text, True, (255, 255, 255))
    r = img.get_rect(center=(w // 2, y))
    canvas.blit(shadow, r.move(3, 3))
    canvas.blit(img, r)

def show_image(path):
    photo = pygame.image.load(path).convert()
    pw, ph = photo.get_size()
    s = min(w / pw, h / ph)
    img = pygame.transform.smoothscale(photo, (int(pw * s), int(ph * s)))
    canvas.fill((0, 0, 0))
    canvas.blit(img, img.get_rect(center=(w // 2, h // 2)))
    present()

# --- one shot: countdown over live preview, flash, capture ---
def take_shot(label):
    end = time.time() + 3
    while time.time() < end:
        draw_preview()
        overlay(str(int(end - time.time()) + 1), big)
        overlay(label, small, y=40)
        present()
    canvas.fill((255, 255, 255))   # screen "flash"
    present()
    dest = time.strftime("captures/%Y%m%d-%H%M%S.jpg")
    cam.switch_mode_and_capture_file(still_cfg, dest)
    print("Saved", dest)
    return dest

# --- build the strip image ---
def make_strip(paths):
    strip = Image.new("RGB", (STRIP_W, STRIP_H), "white")
    pw = STRIP_W - 2 * MARGIN
    ph = (STRIP_H - FOOTER - MARGIN * (SHOTS + 1)) // SHOTS
    for i, p in enumerate(paths):
        photo = ImageOps.fit(Image.open(p), (pw, ph))   # crop to fit, centred
        strip.paste(photo, (MARGIN, MARGIN + i * (ph + MARGIN)))
    draw = ImageDraw.Draw(strip)
    fy = STRIP_H - FOOTER
    draw.text((STRIP_W // 2, fy + 70), TITLE, fill="black",
              font=ImageFont.load_default(size=56), anchor="mm")
    draw.text((STRIP_W // 2, fy + 130), time.strftime("%d %b %Y"), fill="black",
              font=ImageFont.load_default(size=30), anchor="mm")
    out = time.strftime("strips/%Y%m%d-%H%M%S.jpg")
    strip.save(out, quality=95, dpi=(300, 300))
    print("Strip saved", out)
    return out

# --- main loop ---
try:
    while not quitting.is_set() and not shutdown_req.is_set():
        draw_preview()
        overlay("Press the button!", small)
        present()

        if pressed.is_set():
            pressed.clear()
            light.blink(on_time=0.2, off_time=0.2)   # flashes while busy
            shots = []
            for i in range(SHOTS):
                shots.append(take_shot(f"Photo {i + 1} of {SHOTS}"))
                show_image(shots[-1])
                time.sleep(1.5)
            canvas.fill((0, 0, 0))
            overlay("Making your strip...", small)
            present()
            strip = make_strip(shots)
            show_image(strip)
            time.sleep(6)
            pressed.clear()   # ignore presses made during the strip
            light.on()        # ready again
except KeyboardInterrupt:
    pass
finally:
    if shutdown_req.is_set():
        light.off()
        canvas.fill((0, 0, 0))
        overlay("Shutting down...", small, y=h // 2 - 30)
        overlay("Switch off when the", small, y=h // 2 + 20)
        overlay("green light stops", small, y=h // 2 + 55)
        present()
        time.sleep(2)
    light.off()
    cam.stop()
    pygame.quit()
    if shutdown_req.is_set():
        subprocess.run(["sudo", "shutdown", "now"])