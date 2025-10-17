import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk

# --- Display Settings ---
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
image = Image.new("RGB", (ST7789_WIDTH, ST7789_HEIGHT))
draw = ImageDraw.Draw(image)

# Draw a green filled box as the background
draw.rectangle((0, 0, ST7789_WIDTH, ST7789_HEIGHT), fill=(0, 255, 0))

# Draw a smaller inner purple rectangle
draw.rectangle(
    (BORDER, BORDER, ST7789_WIDTH - BORDER, ST7789_HEIGHT - BORDER),
    fill=(170, 0, 136)
)

# Load the font
try:
    font = ImageFont.truetype(FONT_PATH, FONTSIZE)
except IOError:
    print("Default font not found, using alternative.")
    font = ImageFont.load_default()

# --- Handle text rotation separately ---
# Create a temporary, transparent image to hold only the text.
text_image = Image.new("RGBA", (ST7789_WIDTH, ST7789_HEIGHT), (255, 255, 255, 0))
text_draw = ImageDraw.Draw(text_image)

# Calculate the text's bounding box and position for centering
text_bbox = text_draw.textbbox((0, 0), TEXT_CONTENT, font=font)
font_width = text_bbox[2] - text_bbox[0]
font_height = text_bbox[3] - text_bbox[1]
text_x = (ST7789_WIDTH - font_width) // 2
text_y = (ST7789_HEIGHT - font_height) // 2

# Draw the unrotated text onto the temporary transparent image
text_draw.text((text_x, text_y), TEXT_CONTENT, font=font, fill=(255, 255, 0))

# Rotate only the text image
rotated_text_image = text_image.rotate(-ROTATION, expand=True)

# Paste the rotated text back onto the main image
image.paste(rotated_text_image, (0, 0), rotated_text_image)

# --- Final image rotation and Tkinter setup ---
# Rotate the complete image to get the final dimensions
final_image = image.rotate(-ROTATION, expand=True)

FINAL_WIDTH, FINAL_HEIGHT = final_image.size

# --- Tkinter setup (with corrected dimensions) ---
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
