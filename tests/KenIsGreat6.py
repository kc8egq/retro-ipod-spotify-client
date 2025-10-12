import busio
from adafruit_extended_bus import ExtendedSPI as SPI
import board
import displayio
import terminalio
import digitalio
from PIL import Image, ImageDraw, ImageFont
from adafruit_display_text import label
from fourwire import FourWire
from adafruit_st7789 import ST7789

from adafruit_rgb_display import (
    hx8357,
    ili9341,
    ssd1331,
    ssd1351,
    st7735,
    st7789,
)
# First define some constants to allow easy resizing of shapes.
BORDER = 20
FONTSIZE = 24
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
#dc_pin = board.D25
dc_pin = digitalio.DigitalInOut(board.25)
# Create a digital I/O object for the display's reset pin (GPIO24 / physical pin 18)
#reset_pin = board.D24
reset_pin = digitalio.DigitalInOut(board.D24)
# Create a digital I/O object for the display's chip select pin (GPIO8 / physical pin 24)
#cs_pin = board.D8
cs_pint = digitalio.DigitalInOut(board.D8)
# Config for display baudrate (default max is 24mhz):
BAUDRATE = 24000000
# Create the display bus using the corrected pin assignments
display_bus = FourWire(
    spi,chip_select=cs_pin,command=dc_pin,reset=reset_pin
)
# Create the display object (you had this line duplicated, one is sufficient)
disp = st7789.ST7789(
    spi,
    rotation=90,  # 2.2", 2.4", 2.8", 3.2" ILI9341
    cs=cs_pin,
    dc=dc_pin,
    rst=reset_pin,
    baudrate=BAUDRATE
)

# Turn on the Backlight
#backlight = digitalio.DigitalInOut(board.D23) # Corrected: use digitalio.DigitalInOut
#backlight.switch_to_output()
#backlight.value = True

# Create blank image for drawing.
# Make sure to create image with mode 'RGB' for full color.
if disp.rotation % 180 == 90:
    height = disp.width  # we swap height/width to rotate it to landscape!
    width = disp.height
else:
    width = disp.width  # we swap height/width to rotate it to landscape!
    height = disp.height

image = Image.new("RGB", (width, height))

# Get drawing object to draw on image.
draw = ImageDraw.Draw(image)

# Draw a green filled box as the background
draw.rectangle((0, 0, width, height), fill=(0, 255, 0))
disp.image(image)

# Draw a smaller inner purple rectangle
draw.rectangle((BORDER, BORDER, width - BORDER - 1, height - BORDER - 1), fill=(170, 0, 136))

# Load a TTF Font
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", FONTSIZE)

# Draw Some Text
text = "Ken is Great!"
(font_width, font_height) = font.getsize(text)
draw.text(
    (width // 2 - font_width // 2, height // 2 - font_height // 2),
    text,
    font=font,
    fill=(255, 255, 0),
)

# Display image.
disp.image(image)
