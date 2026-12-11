#!/usr/bin/python3

import subprocess
import tkinter as tk
from pathlib import Path
from tkinter import ttk

PROJECT_ROOT = Path(__file__).resolve().parents[1]

WINDOW_SIZE = "300x110"
FILL = "WENS"


def run_script(name: str) -> None:
    subprocess.run(
        ["bash", str(PROJECT_ROOT / "catch" / name)],
        cwd=PROJECT_ROOT,
        check=False,
    )


root = tk.Tk()
root.geometry(WINDOW_SIZE)
root.title("Project Mgmt")

frame = ttk.Frame(root, padding=10)
frame.pack(anchor=tk.N, fill=tk.BOTH, expand=1, side=tk.LEFT)
root.columnconfigure(0, weight=1)
root.rowconfigure(0, weight=1)

frame.grid(column=0, row=0, sticky=FILL)
ttk.Button(
    frame,
    text="Update: Breathe",
    command=lambda: run_script("breathe_sensordata.sh"),
).grid(column=1, row=0, sticky=FILL)
ttk.Button(
    frame,
    text="Update: Lon AQN",
    command=lambda: run_script("doLonAQNDailyUpdate.sh"),
).grid(column=1, row=1, sticky=FILL)
ttk.Button(frame, text="Quit", command=root.destroy).grid(
    column=1, row=2, sticky=FILL
)

frame.columnconfigure(1, weight=1)
frame.rowconfigure(3, weight=1)

root.mainloop()
