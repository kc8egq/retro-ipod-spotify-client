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
dc_pin = board.D25
# Create a digital I/O object for the display's reset pin (GPIO24 / physical pin 18)
rst_pin = board.D24
# Create a digital I/O object for the display's chip select pin (GPIO8 / physical pin 24)
cs_pin = board.D8
# Create the display bus using the corrected pin assignments
display_bus = FourWire(
    spi,chip_select=cs_pin,command=dc_pin,reset=rst_pin
)
# Create the display object (you had this line duplicated, one is sufficient)
display = ST7789(
    display_bus,
    width=240,
    height=240,
    rowstart=80,
    bgr=True,
    invert=True,
    rotation=90
)

# Turn on the Backlight
#backlight = digitalio.DigitalInOut(board.D23) # Corrected: use digitalio.DigitalInOut
#backlight.switch_to_output()
#backlight.value = True

# Make the display context
splash = displayio.Group()
display.root_group = splash

color_bitmap = displayio.Bitmap(240, 240, 1)
color_palette = displayio.Palette(1)
color_palette[0] = 0x00FF00  # Bright Green

bg_sprite = displayio.TileGrid(color_bitmap, pixel_shader=color_palette, x=0, y=0)
splash.append(bg_sprite)

# Draw a smaller inner rectangle
inner_bitmap = displayio.Bitmap(200, 200, 1)
inner_palette = displayio.Palette(1)
inner_palette[0] = 0xAA0088  # Purple
inner_sprite = displayio.TileGrid(inner_bitmap, pixel_shader=inner_palette, x=20, y=20)
splash.append(inner_sprite)

# Draw a label
text_group = displayio.Group(scale=2, x=50, y=120)
text = "Ken is Great!"
text_area = label.Label(terminalio.FONT, text=text, color=0xFFFF00)
text_group.append(text_area)  # Subgroup for text scaling
splash.append(text_group)

while True:
    pass
