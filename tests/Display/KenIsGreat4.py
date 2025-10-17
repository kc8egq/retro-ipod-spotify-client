import busio
from adafruit_extended_bus import ExtendedSPI as SPI
import board
import displayio
import terminalio
import digitalio
from adafruit_display_text import label
from fourwire import FourWire
from adafruit_st7789 import ST7789
import time

# Release any resources currently in use for the displays
displayio.release_displays()

# Pin configuration based on your provided wiring:
# DC: Pin 22 (GPIO25)
# RST: Pin 18 (GPIO24)
# DIN: Pin 19 (GPIO10, MOSI)
# CLK: Pin 23 (GPIO11, SCLK)
# CS: Pin 24 (GPIO8, CE0)
# BL: Pin 16 (GPIO23, Backlight)

# Create the SPI bus using the hardware pins for the Raspberry Pi's standard SPI0
# The `board` module automatically handles the correct pins for SCLK, MOSI, and MISO.
spi = SPI(0, 1)

# Create a digital I/O object for the display's DC pin (GPIO25 / physical pin 22)
dc_pin = digitalio.DigitalInOut(board.D25)
# Create a digital I/O object for the display's reset pin (GPIO24 / physical pin 18)
rst_pin = digitalio.DigitalInOut(board.D24)
# Create a digital I/O object for the display's chip select pin (GPIO8 / physical pin 24)
cs_pin = digitalio.DigitalInOut(board.D8)
# Create the display bus using the corrected pin assignments
display_bus = FourWire(
    spi,
    command=board.D25,
    chip_select=board.D8,
    reset=board.D24
)

# Create the display object (you had this line duplicated, one is sufficient)
display = ST7789(
    display_bus,
    width=240,
    height=240,
    rowstart=80,
    colstart=0,
)

# Turn on the Backlight
#backlight = digitalio.DigitalInOut(board.D23) # Corrected: use digitalio.DigitalInOut
#backlight.switch_to_output()
#backlight.value = True

# Make the display context
splash = displayio.Group()
display.root_group = splash

# Create a text label
text_area = label.Label(
    terminalio.FONT,
    text="Ken is Great!",
    color=0xFFFF00,
    x=40,
    y=120
)
splash.append(text_area)

while True:
    pass
