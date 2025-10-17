import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk

# --- Display Settings from original code ---
# The correct physical dimensions for a 240x320 ST7789 display.
ST7789_WIDTH = 240
ST7789_HEIGHT = 320
ROTATION = 270 # As per your original code

# Create the initial image with the *native* dimensions.
image = Image.new("RGB", (ST7789_WIDTH, ST7789_HEIGHT))
draw = ImageDraw.Draw(image)

# Other display settings
BORDER = 20
FONTSIZE = 25

# --- PIL Image processing (drawing on the native-size image) ---
# Draw a green filled box as the background
draw.rectangle((0, 0, ST7789_WIDTH, ST7789_HEIGHT), fill=(0, 255, 0))

# Draw a smaller inner purple rectangle
draw.rectangle((BORDER, BORDER, ST7789_WIDTH - BORDER, ST7789_HEIGHT - BORDER), fill=(170, 0, 136))

# Load a TTF Font
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", FONTSIZE)
except IOError:
    print("Default font not found, using alternative.")
    font = ImageFont.load_default()

# Draw Some Text
text = "Ken is Great!"
# Calculate text bounding box
left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
font_width = right - left
font_height = bottom - top

draw.text(
    (ST7789_WIDTH // 2 - font_width // 2, ST7789_HEIGHT // 2 - font_height // 2),
    text,
    font=font,
    fill=(255, 255, 0),
)

# --- Rotation and Tkinter setup ---
# Rotate the image to match the hardware display's orientation
if ROTATION != 0:
    rotated_image = image.rotate(-ROTATION, expand=True) # expand=True adjusts the canvas size
else:
    rotated_image = image

# Get the final dimensions of the rotated image
FINAL_WIDTH, FINAL_HEIGHT = rotated_image.size

# --- Tkinter setup (with corrected dimensions) ---
root = tk.Tk()
root.title("ST7789 Virtual Display")
root.wm_attributes("-topmost", 1)
root.overrideredirect(True)
root.geometry(f"{FINAL_WIDTH}x{FINAL_HEIGHT}+0+0")

canvas = tk.Canvas(root, width=FINAL_WIDTH, height=FINAL_HEIGHT, highlightthickness=0)
canvas.pack()

# Convert the Pillow image to a Tkinter-compatible PhotoImage
tk_image = ImageTk.PhotoImage(rotated_image)

# Update the canvas with the new image
canvas.create_image(0, 0, anchor=tk.NW, image=tk_image)

# Start the Tkinter event loop
root.mainloop()

