import tkinter as tk
from PIL import Image, ImageTk

try:
    root = tk.Tk()
    root.title("Verification")
    root.geometry("200x100")
    label = tk.Label(root, text="If you see this, Tkinter and Pillow are working!")
    label.pack(pady=20)
    root.mainloop()
except Exception as e:
    print(f"An error occurred: {e}")
