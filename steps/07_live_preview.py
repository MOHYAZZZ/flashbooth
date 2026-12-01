import os, time, threading, pygame
from picamera2 import Picamera2
os.environ.setdefault("SDL_VIDEODRIVER", "kmsdrm")
os.environ["LIBCAMERA_LOG_LEVELS"] = "*:ERROR"
ROTATION = -90   # same number as your other files

# --- screen ---
pygame.init()
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
pygame.mouse.set_visible(False)
sw, sh = screen.get_size()
w, h = (sh, sw) if ROTATION in (90, -90) else (sw, sh)
canvas = pygame.Surface((w, h))
big = pygame.font.Font(None, min(w, h))
small = pygame.font.Font(None, 40)

# --- camera: small fast mode for preview, bigger mode for the photo ---
cam = Picamera2()
preview_cfg = cam.create_preview_configuration(main={"size": (1280, 720), "format": "RGB888"})
still_cfg = cam.create_still_configuration(main={"size": (2304, 1296)})
cam.configure(preview_cfg)
cam.start()
os.makedirs("captures", exist_ok=True)

# --- Enter in the SSH window = button (runs alongside the preview) ---
pressed, quitting = threading.Event(), threading.Event()
def keyboard():
    while True:
        if input("Enter = take photo, q = quit: ").strip().lower() == "q":
            quitting.set()
            return
        pressed.set()
threading.Thread(target=keyboard, daemon=True).start()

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

def overlay(text, font):
    shadow = font.render(text, True, (0, 0, 0))
    img = font.render(text, True, (255, 255, 255))
    r = img.get_rect(center=(w // 2, h // 2))
    canvas.blit(shadow, r.move(3, 3))
    canvas.blit(img, r)

def show_photo(path):
    photo = pygame.image.load(path).convert()
    pw, ph = photo.get_size()
    s = min(w / pw, h / ph)
    img = pygame.transform.smoothscale(photo, (int(pw * s), int(ph * s)))
    canvas.fill((0, 0, 0))
    canvas.blit(img, img.get_rect(center=(w // 2, h // 2)))
    present()

frames, t0 = 0, time.time()
while not quitting.is_set():
    draw_preview()
    overlay("Press the button!", small)
    present()
    frames += 1
    if time.time() - t0 >= 5:
        print(f"Preview speed: {frames / (time.time() - t0):.1f} fps")
        frames, t0 = 0, time.time()

    if pressed.is_set():
        pressed.clear()
        end = time.time() + 3
        while time.time() < end:
            draw_preview()
            overlay(str(int(end - time.time()) + 1), big)
            present()
        canvas.fill((255, 255, 255))   # the "flash"
        present()
        dest = time.strftime("captures/%Y%m%d-%H%M%S.jpg")
        cam.switch_mode_and_capture_file(still_cfg, dest)
        print("Saved", dest)
        show_photo(dest)
        time.sleep(3)

cam.stop()
pygame.quit()