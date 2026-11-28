import tkinter as tk

class View:
    def __init__(self, root):
        self.root = root
        self.root.title("Softbeard Ipod")
        
        self.label = tk.Label(root, text="Enter your name:")
        self.label.pack()
        
        self.entry = tk.Entry(root)
        self.entry.pack()
        
        self.button = tk.Button(root, text="Greet")
        self.button.pack()
        
        self.message_label = tk.Label(root, text="")
        self.message_label.pack()
        
    def set_greet_command(self, command):
        self.button.config(command=command)
        
    def get_name(self):
        return self.entry.get()
    
    def set_greeting(self, message):
        self.message_label.config(text=message)