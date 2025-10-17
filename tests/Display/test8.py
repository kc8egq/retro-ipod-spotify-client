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

# --- Create the final, rotated image ---
final_image = Image.new("RGB", (FINAL_WIDTH, FINAL_HEIGHT))
draw = ImageDraw.Draw(final_image)

# Draw the background rectangles on the final, rotated canvas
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

# --- Draw and rotate the text on a temporary, transparent image ---
# Get the unrotated text bounding box
text_bbox = draw.textbbox((0, 0), TEXT_CONTENT, font=font)
text_width = text_bbox - text_bbox
text_height = text_bbox - text_bbox

# Create a transparent image just large enough for the unrotated text
text_image = Image.new("RGBA", (text_width, text_height), (255, 255, 255, 0))
text_draw = ImageDraw.Draw(text_image)

# Draw the text onto the transparent image
text_draw.text((0, 0), TEXT_CONTENT, font=font, fill=(255, 255, 0))

# Rotate the text image by the same amount as the display
rotated_text_image = text_image.rotate(-ROTATION, expand=True)

# Paste the rotated text onto the final image, centered
paste_x = (FINAL_WIDTH - rotated_text_image.width) // 2
paste_y = (FINAL_HEIGHT - rotated_text_image.height) // 2

# Paste using the rotated image as a mask to preserve transparency
final_image.paste(rotated_text_image, (paste_x, paste_y), rotated_text_image)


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
