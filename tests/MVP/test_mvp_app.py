import tkinter as tk
from tkinter import messagebox

from Model.model import Model
from Presenter.presenter import Presenter
from View.view_model import View

def main():
    root = tk.Tk()
    model = Model()
    presenter = Presenter(model, view)
    root.mainloop()
if __name__ == "__main__":
    main()