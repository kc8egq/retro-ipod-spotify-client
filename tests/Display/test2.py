import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk

# --- Display Settings from original code ---
# These are used to configure the PIL image and the Tkinter window
# Dimensions of the ST7789 display
ST7789_WIDTH = 240
ST7789_HEIGHT = 320
ROTATION = 0 # 2.0" ST7789

# Calculate dimensions after rotation
if ROTATION % 180 == 90:
    WIDTH = ST7789_HEIGHT
    HEIGHT = ST7789_WIDTH
else:
    WIDTH = ST7789_WIDTH
    HEIGHT = ST7789_HEIGHT

# Other display settings
BORDER = 20
FONTSIZE = 30

# --- Tkinter setup ---
# Create the main window
root = tk.Tk()
root.title("ST7789 Virtual Display")

# Set the window to stay on top, useful for kiosk-like applications
root.wm_attributes("-topmost", 1)

# To run in fullscreen in Openbox (remove window decorations)
# You may need to experiment with this based on your Openbox config
root.overrideredirect(True)
root.geometry(f"{WIDTH}x{HEIGHT}+0+0") # Place at top-left of screen

# Create a Canvas to draw on
canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, highlightthickness=0)
canvas.pack()

# --- PIL Image processing ---
# Create a blank Image for drawing
image = Image.new("RGB", (WIDTH, HEIGHT))

# Get a drawing context for the image
draw = ImageDraw.Draw(image)

# Draw a green filled box as the background
draw.rectangle((0, 0, WIDTH, HEIGHT), fill=(0, 255, 0))

# Draw a smaller inner purple rectangle
draw.rectangle((BORDER, BORDER, WIDTH - BORDER, HEIGHT - BORDER), fill=(170, 0, 136))

# Load a TTF Font
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", FONTSIZE)
except IOError:
    print("Default font not found, using alternative.")
    font = ImageFont.load_default()

# Draw Some Text
text = "Ken is Great!"
# Calculate text position for centering
text_bbox = draw.textbbox((0, 0), text, font=font)
font_width = text_bbox[2] - text_bbox[0]
font_height = text_bbox[3] - text_bbox[1]

draw.text(
    (WIDTH // 2 - font_width // 2, HEIGHT // 2 - font_height // 2),
    text,
    font=font,
    fill=(255, 255, 0),
)

# Rotate the image to match the hardware display's orientation
if ROTATION != 0:
    image = image.rotate(-ROTATION, expand=True) # expand=True adjusts canvas size

# --- Update Tkinter with the final image ---
# Convert the Pillow image to a Tkinter-compatible PhotoImage
tk_image = ImageTk.PhotoImage(image)

# Update the canvas with the new image
canvas.create_image(0, 0, anchor=tk.NW, image=tk_image)

# Start the Tkinter event loop
root.mainloop()
