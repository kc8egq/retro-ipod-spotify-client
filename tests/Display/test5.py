import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk

# --- Display Settings ---
# The correct native dimensions for a 240x320 ST7789 display.
ST7789_WIDTH = 240
ST7789_HEIGHT = 320
ROTATION = 270

# --- Text and Style Settings ---
BORDER = 20
FONTSIZE = 25
TEXT_CONTENT = "Ken is Great!"
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# --- Create and draw on the native-size image ---
# Create an initial, unrotated image with the display's native dimensions.
# Use 'RGBA' mode for a transparent background.
image = Image.new("RGBA", (ST7789_WIDTH, ST7789_HEIGHT), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)

# Create the solid-color background rectangles on a separate image
background_image = Image.new("RGB", (ST7789_WIDTH, ST7789_HEIGHT))
background_draw = ImageDraw.Draw(background_image)
background_draw.rectangle((0, 0, ST7789_WIDTH, ST7789_HEIGHT), fill=(0, 255, 0))
background_draw.rectangle(
    (BORDER, BORDER, ST7789_WIDTH - BORDER, ST7789_HEIGHT - BORDER),
    fill=(170, 0, 136)
)

# Paste the background onto the main image.
image.paste(background_image, (0, 0))


# Load the font
try:
    font = ImageFont.truetype(FONT_PATH, FONTSIZE)
except IOError:
    print("Default font not found, using alternative.")
    font = ImageFont.load_default()

# Calculate the text's bounding box and position for centering
text_bbox = draw.textbbox((0, 0), TEXT_CONTENT, font=font)
font_width = text_bbox[2] - text_bbox[0]
font_height = text_bbox[3] - text_bbox[1]
text_x = (ST7789_WIDTH - font_width) // 2
text_y = (ST7789_HEIGHT - font_height) // 2

# Draw the unrotated text onto the main image
draw.text((text_x, text_y), TEXT_CONTENT, font=font, fill=(255, 255, 0))

# --- Final image rotation and Tkinter setup ---
# Rotate the complete image to get the final dimensions
final_image = image.rotate(-ROTATION, expand=True)

# --- Tkinter setup (with corrected dimensions) ---
FINAL_WIDTH, FINAL_HEIGHT = final_image.size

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
