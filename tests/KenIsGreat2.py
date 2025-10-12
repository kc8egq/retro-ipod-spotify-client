import busio
from adafruit_extended_bus import ExtendedSPI as SPI
import board
import displayio
import terminalio
from adafruit_display_text import label
from fourwire import FourWire
from adafruit_st7789 import ST7789

# Release any resources currently in use for the displays
displayio.release_displays()

# Initialize the ExtendedSPI object with the bus and device IDs.
# Your "ls /dev/spi*" output shows that /dev/spidev0.1 exists.
# This means the bus ID is 0 and the device ID (chip select) is 1.
# Correct usage of ExtendedSPI: SPI(bus_id, chip_select)
spi = SPI(0, 1) # This corresponds to /dev/spidev0.1

# Now proceed with the rest of your display setup code.
# The following assumes your hardware connections are correct.

# Create the display bus
display_bus = FourWire(
    spi,
    command=board.D7,  # Example command pin
    chip_select=board.D8, # You can use the GPIO pin for the chip select
    reset=board.D9,    # Example reset pin
)

# Create the display object
display = ST7789(
    display_bus,
    width=240,
    height=240,
    rowstart=80,
    colstart=0,
)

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
