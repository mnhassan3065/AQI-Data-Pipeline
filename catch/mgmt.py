#!/usr/bin/python3

import subprocess as sub

from tkinter import *
from tkinter import ttk

WINDOW_SIZE = "300x110"
fill = "WENS"

root = Tk()
root.geometry(WINDOW_SIZE)

root.title('Project Mgmt')

frm = ttk.Frame(root, padding=10)
frm.pack(anchor=N, fill=BOTH, expand=1, side=LEFT)
root.columnconfigure(0, weight=1)
root.rowconfigure(0, weight=1)

frm.grid( column=0, row=0, sticky=fill )
ttk.Button(frm, text="Update: Breathe", command=lambda: sub.call('./catch/breathe-sensordata.sh') ).grid(column=1, row=0, sticky=fill)
ttk.Button(frm, text="Update: Lon AQN", command=lambda: sub.call('./catch/doLonAQNDailyUpdate.sh') ).grid(column=1, row=1, sticky=fill)
ttk.Button(frm, text="Quit", command=root.destroy).grid(column=1, row=2, sticky=fill)

frm.columnconfigure(1, weight=1)
frm.rowconfigure(3, weight=1)

root.mainloop()


