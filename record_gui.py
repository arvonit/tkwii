import mss
import util
import pygame
import time
import json
import tkinter as tk
from tkinter import ttk


class App(tk.Frame):
    def __init__(self):
        # super.__init__()
        self.sct = mss.mss()
        self.record = False

        pygame.init()

    def on_record(self):
        """Handles pressing the record button."""
        # Ensure controller is connected
        if pygame.joystick.get_count() < 1:
            print("error")

        # Focus on Mario Kart Wii window
        if not util.focus_dolphin():
            print("error")

        # Get bounds of window
        bounds = util.get_dolphin_bounds()
        if not bounds:
            print("error")

        timestamp = int(time.time())
        controller = pygame.joystick.Joystick(0)  # Assume controller is first connected
        data = {}

        while self.record:
            # Take screenshot of game
            file = f"data/{timestamp}/images/screenshot_{i + 1}.png"
            screenshot = self.sct.grab(bounds)

            # Read controller for that frame
            data[file] = util.read_controller(controller)

            # Save screenshot to disk
            mss.tools.to_png(screenshot.rgb, screenshot.size, output=file)

        # Save controller reading map to disk
        with open(f"data/{timestamp}/out.json", "w+") as f:
            json.dump(map, f, indent=4)


from tkinter import Tk, Button, Frame, Entry, END
from PIL import ImageTk


class ABC(ttk.Frame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.pack()
        self.make_widgets()

    def make_widgets(self):
        # don't assume that self.parent is a root window.
        # instead, call `winfo_toplevel to get the root window
        self.winfo_toplevel().title("Simple Prog")
        self.winfo_toplevel().geometry("660x325")
        self.winfo_toplevel().resizable(False, False)

        # this adds something to the frame, otherwise the default
        # size of the window will be very small
        label = ttk.Entry(self)
        label.pack(side="top", fill="x")

        # TensorKart
        # Panels
        top_half = ttk.Frame(self)
        top_half.pack(side=tk.TOP, expand=True, padx=5, pady=5)
        message = ttk.Label(
            self, text="(Note: UI updates are disabled while recording)"
        )
        message.pack(side=tk.TOP, padx=5)
        bottom_half = ttk.Frame(self)
        bottom_half.pack(side=tk.LEFT, padx=5, pady=10)

        # Images
        self.img_panel = ttk.Label(
            top_half, image=ImageTk.PhotoImage("RGB", size=(320, 240))
        )  # Placeholder
        self.img_panel.pack(side=tk.LEFT, expand=False, padx=5)

        # Joystick
        # self.init_plot()
        # self.PlotCanvas = FigCanvas(figure=self.fig, master=top_half)
        # self.PlotCanvas.get_tk_widget().pack(side=tk.RIGHT, expand=False, padx=5)

        # Recording
        # textframe = tk.Frame(bottom_half, width=332, height=15, padx=5)
        # textframe.pack(side=tk.LEFT)
        # textframe.pack_propagate(0)
        # self.outputDirStrVar = tk.StringVar()
        # self.txt_outputDir = tk.Entry(
        #     textframe, textvariable=self.outputDirStrVar, width=100
        # )
        # self.txt_outputDir.pack(side=tk.LEFT)
        # self.outputDirStrVar.set(
        #     "samples/" + datetime.now().strftime("%Y-%m-%d_%H:%M:%S")
        # )

        self.record_button = ttk.Button(bottom_half, text="Record", command=None)
        self.record_button.pack(side=tk.LEFT, padx=5)


if __name__ == "__main__":
    root = Tk()
    abc = ABC(root)
    root.mainloop()
