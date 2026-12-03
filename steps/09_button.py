from gpiozero import Button, LED
from signal import pause

button = Button(16)   # pin 36, other side to GND (pin 34)
light = LED(26)       # pin 37, other side to GND (pin 39)

def pressed():
    print("Pressed!")
    light.off()

def released():
    print("Released")
    light.on()

button.when_pressed = pressed
button.when_released = released
light.on()
print("Light should be on. Press the button (Ctrl+C to stop)")
pause()