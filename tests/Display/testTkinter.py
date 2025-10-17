import tkinter as tk

def on_button_click():
    """Function to be called when the button is clicked."""
    label.config(text="Button Clicked!")

# Create the main window
root = tk.Tk()
root.title("Simple Tkinter GUI")
root.geometry("300x150")

# Create a label widget
label = tk.Label(root, text="Welcome to Tkinter!")
label.pack(pady=20) # Add vertical padding

# Create a button widget
button = tk.Button(root, text="Click Me", command=on_button_click)
button.pack()

# Start the Tkinter event loop
root.mainloop()
