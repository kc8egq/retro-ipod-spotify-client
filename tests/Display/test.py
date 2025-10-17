# Re-import all necessary modern libraries
import board
import busio
import displayio
from adafruit_st7789 import ST7789

# Make sure to import the ExtendedSPI for Raspberry Pi if needed
from adafruit_extended_bus import ExtendedSPI as SPI

def run_st7789_display():
    # Hardware pins based on your wiring
    # SCLK = board.SCK, MOSI = board.MOSI, MISO = board.MISO are default for SPI0
    display_bus = displayio.FourWire(
        SPI(0, 1),
        command=board.D25,  # DC pin
        chip_select=board.CE0, # CS pin
        reset=board.D24,      # RST pin
        baudrate=24000000
    )
    
    # Initialize the ST7789 display with the displayio bus
    disp = ST7789(
        display_bus,
        rotation=270,
        width=240,  # Example width, adjust as needed
        height=240, # Example height, adjust as needed
    )

    # Make a displayio group to hold the content
    main_group = displayio.Group()
    disp.root_group = main_group
    
    # ... (the rest of your drawing logic using displayio)

    # For now, we'll just put some text on the screen
    from adafruit_display_text import label
    from terminalio import FONT
    
    splash = displayio.Group()
    main_group.append(splash)
    
    color_bitmap = displayio.Bitmap(240, 240, 1)
    color_palette = displayio.Palette(1)
    color_palette[0] = 0x00FF00  # Green
    bg_sprite = displayio.TileGrid(color_bitmap, pixel_shader=color_palette, x=0, y=0)
    splash.append(bg_sprite)
    
    text_area = label.Label(FONT, text="Ken is Great!", color=0xFFFF00)
    text_area.x = 20
    text_area.y = 120
    splash.append(text_area)

    # The rest of your code to update the screen will need to be re-written
    # to use displayio objects, which are handled by the library's background
    # thread automatically.
    
    # Keep the thread alive forever
    while True:
        # The main thread can communicate changes to this displayio thread
        time.sleep(1)
