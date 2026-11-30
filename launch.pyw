"""Console-free launcher using the project's virtual environment."""
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

base = Path(__file__).resolve().parent
pythonw = base / ".venv" / "Scripts" / "pythonw.exe"
try:
    if not pythonw.exists():
        raise FileNotFoundError("Run setup.cmd in the PulsePC folder first.")
    if Path(sys.executable).resolve() != pythonw.resolve():
        subprocess.Popen([str(pythonw), str(Path(__file__).resolve()), *sys.argv[1:]], cwd=base)
    else:
        os.chdir(base)
        from overlay_studio import main
        main()
except Exception as error:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("PulsePC could not start", str(error), parent=root)
    root.destroy()
