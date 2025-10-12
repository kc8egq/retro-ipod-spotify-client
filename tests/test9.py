import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk

# --- Display Settings ---
# Correct native dimensions for a 240x320 ST7789 display.
ST7789_WIDTH = 240
ST7789_HEIGHT = 320
ROTATION = 270

# --- Text and Style Settings ---
BORDER = 20
FONTSIZE = 25
TEXT_CONTENT = "Ken is Great!"
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# --- Determine the dimensions of the final, rotated image ---
if ROTATION % 180 == 90:
    FINAL_WIDTH = ST7789_HEIGHT
    FINAL_HEIGHT = ST7789_WIDTH
else:
    FINAL_WIDTH = ST7789_WIDTH
    FINAL_HEIGHT = ST7789_HEIGHT

# --- Create and draw on the final image ---
final_image = Image.new("RGB", (FINAL_WIDTH, FINAL_HEIGHT))
draw = ImageDraw.Draw(final_image)

# Draw the background rectangles on the final canvas
draw.rectangle((0, 0, FINAL_WIDTH, FINAL_HEIGHT), fill=(0, 255, 0))
draw.rectangle(
    (BORDER, BORDER, FINAL_WIDTH - BORDER, FINAL_HEIGHT - BORDER),
    fill=(170, 0, 136)
)

# Load the font
try:
    font = ImageFont.truetype(FONT_PATH, FONTSIZE)
except IOError:
    print("Default font not found, using alternative.")
    font = ImageFont.load_default()

# --- Draw rotated text directly on the final image ---
# Use the unrotated text bounding box for sizing, then calculate rotation
temp_draw = ImageDraw.Draw(Image.new('RGB', (1, 1)))
left, top, right, bottom = temp_draw.textbbox((0, 0), TEXT_CONTENT, font=font)
text_width = right - left
text_height = bottom - top

# Calculate centered position for the rotated text
# Note: In a 270 degree rotation, the width of the text becomes the height, and vice versa.
rotated_width = text_height
rotated_height = text_width
text_x = (FINAL_WIDTH - rotated_width) // 2
text_y = (FINAL_HEIGHT - rotated_height) // 2

# Draw the text with rotation
draw.text(
    (text_x, text_y),
    TEXT_CONTENT,
    font=font,
    fill=(255, 255, 0),
    rotation=ROTATION
)

# --- Tkinter setup ---
root = tk.Tk()
root.title("ST7789 Virtual Display")
root.wm_attributes("-topmost", 1)
root.overrideredirect(True)
root.geometry(f"{FINAL_WIDTH}x{FINAL_HEIGHT}+0+0")

canvas = tk.Canvas(root, width=FINAL_WIDTH, height=FINAL_HEIGHT, highlightthickness=0)
canvas.pack()

# Convert the final Pillow image to a Tkinter-compatible PhotoImage
tk_image = ImageTk.PhotoImage(final_image)

# Update the canvas with the new image
canvas.create_image(0, 0, anchor=tk.NW, image=tk_image)

# Start the Tkinter event loop
root.mainloop()
