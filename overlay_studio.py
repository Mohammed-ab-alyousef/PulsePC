from pathlib import Path
import ctypes
from ctypes import wintypes
import json
import os
import re
import sys
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk
import winreg

BASE = Path(__file__).resolve().parent

from dashboard import Dashboard
from overlay import TRANSPARENT_COLOR, make_clickthrough

DATA = Path(os.environ["LOCALAPPDATA"]) / "PulsePC"
CONFIG = DATA / "overlay.json"
KEYS = {"CPU USAGE":"CPU", "CPU TEMPERATURE":"CPU �C", "GPU USAGE":"GPU",
        "GPU TEMPERATURE":"GPU �C", "RAM USAGE":"RAM", "VRAM":"VRAM", "GPU POWER":"PWR"}
CORNERS = ("Top right", "Top left", "Bottom right", "Bottom left")
DEFAULT = dict(layout="Horizontal", corner="Top right", font=9, opacity=95, interval=1000,
               monitor="", compact=True, smart=False, warm=80, hot=90, offset=None,
               visible=list(KEYS), colors=dict(zip(KEYS, ["#58dfa7","#8ee7bf","#75baff","#96d4ff","#f0ce72","#cba5ff","#ffa686"])))

def screens():
    result = {}
    class Info(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("screen", wintypes.RECT), ("work", wintypes.RECT),
                    ("flags", wintypes.DWORD), ("device", wintypes.WCHAR * 32)]
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, wintypes.HDC,
                                  ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    @callback
    def collect(handle, dc, rect, param):
        info = Info()
        info.size = ctypes.sizeof(info)
        if ctypes.windll.user32.GetMonitorInfoW(wintypes.HANDLE(handle), ctypes.byref(info)):
            r = info.screen
            result[info.device.split(chr(92))[-1]] = (r.left, r.top, r.right, r.bottom)
        return True
    ctypes.windll.user32.EnumDisplayMonitors(None, None, collect, 0)
    return dict(sorted(result.items()))

def preferences():
    cfg = {**DEFAULT, "colors":dict(DEFAULT["colors"])}
    try:
        raw = json.loads(CONFIG.read_text(encoding="utf-8"))
        for k, v in DEFAULT.items():
            if k in raw and type(raw[k]) is type(v):
                cfg[k] = raw[k]
        off = raw.get("offset")
        if isinstance(off,list) and len(off)==2 and all(type(x) is int for x in off):
            cfg["offset"] = off
        cfg["visible"] = [k for k in KEYS if k in cfg["visible"]] or list(KEYS)
        cfg["colors"] = {k: str(cfg["colors"].get(k)) if re.fullmatch(r"#[0-9a-fA-F]{6}",str(cfg["colors"].get(k))) else DEFAULT["colors"][k] for k in KEYS}
    except (OSError, ValueError, TypeError, AttributeError):
        return DEFAULT.copy()
    return cfg

class CustomDashboard(Dashboard):
    def __init__(self, root):
        self.cfg = preferences()
        self.monitors = screens() or {"DISPLAY1":(0,0,root.winfo_screenwidth(),root.winfo_screenheight())}
        self.labels = {}
        self.editor = None
        self.dragging = False
        super().__init__(root)
        self.sessions_dir = DATA / "sessions"
        self.overlay_position.set(self.cfg["corner"])
        self.position_selector.bind("<<ComboboxSelected>>", self.set_corner)
        root.title("PulsePC  Overlay Studio")
        head = self.position_selector.master
        ttk.Button(head,text="Customize overlay",command=self.settings).pack(side="right")
        ttk.Button(head,text="Exit",command=self.close).pack(side="right")
        root.after(350,self.open_compact)

    def save(self):
        DATA.mkdir(parents=True,exist_ok=True)
        tmp = CONFIG.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(self.cfg,indent=2),encoding="utf-8")
        tmp.replace(CONFIG)

    def set_corner(self,event):
        self.cfg.update(corner=self.overlay_position.get(),offset=None)
        self.save()

    def settings(self):
        if self.editor and self.editor.winfo_exists():
            self.editor.lift()
            return
        w = self.editor = tk.Toplevel(self.root)
        w.title("PulsePC  ????? ?????")
        form = ttk.Frame(w,padding=14)
        form.pack()
        def choice(row,title,key,options):
            ttk.Label(form,text=title).grid(row=row,column=0,sticky="w")
            v = tk.StringVar(value=self.cfg[key])
            c = ttk.Combobox(form,textvariable=v,values=options,state="readonly",width=16)
            c.grid(row=row,column=1,sticky="ew")
            def apply(event):
                self.cfg[key] = int(v.get()) if type(DEFAULT[key]) is int else v.get()
                if key in ("corner","monitor"):
                    self.cfg["offset"] = None
                    self.overlay_position.set(self.cfg["corner"])
                self.save()
            c.bind("<<ComboboxSelected>>",apply)
        self.cfg["monitor"] = self.monitor()
        for row,(name,key,opts) in enumerate([
            ("???????","layout",("Horizontal","Vertical")),("???????","corner",CORNERS),
            ("??????","monitor",tuple(self.monitors)),("??? ????","font",(8,9,10,12,14,16,20)),
            ("???????? %","opacity",(30,50,65,80,90,95,100)),("??????? ??????? ?????","interval",(500,1000,2000,5000)),
            ("????? ????? �C","warm",(65,70,75,80,85)),("????? ????? �C","hot",(90,95,100))]):
            choice(row,name,key,opts)
        def toggle(key,v):
            self.cfg[key] = v.get()
            self.save()
        for i,(k,title) in enumerate([("compact","??? ?????"),("smart","????? ????? ???????")]):
            v=tk.BooleanVar(value=self.cfg[k])
            ttk.Checkbutton(form,text=title,variable=v,command=lambda k=k,v=v:toggle(k,v)).grid(row=8,column=i)
        def visible(k,v):
            selected=set(self.cfg["visible"])
            if v.get(): selected.add(k)
            else: selected.discard(k)
            if not selected:
                v.set(True)
                return
            self.cfg["visible"]=[m for m in KEYS if m in selected]
            self.save()
        for row,k in enumerate(KEYS,9):
            v=tk.BooleanVar(value=k in self.cfg["visible"])
            ttk.Checkbutton(form,text=k,variable=v,command=lambda k=k,v=v:visible(k,v)).grid(row=row,column=0,sticky="w")
            btn=tk.Button(form,text="?????? ?????",bg=self.cfg["colors"][k])
            def pick(k=k,btn=btn):
                color=colorchooser.askcolor(self.cfg["colors"][k],parent=w)[1]
                if color:
                    self.cfg["colors"][k]=color
                    btn.configure(bg=color)
                    self.save()
            btn.configure(command=pick)
            btn.grid(row=row,column=1,sticky="ew")
        path=r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as h:
            try: enabled=winreg.QueryValueEx(h,"PulsePC")[0] == self.start_command()
            except FileNotFoundError: enabled=False
        autostart=tk.BooleanVar(value=enabled)
        def startup():
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path,0,winreg.KEY_SET_VALUE) as h:
                if autostart.get(): winreg.SetValueEx(h,"PulsePC",0,winreg.REG_SZ,self.start_command())
                else:
                    try: winreg.DeleteValue(h,"PulsePC")
                    except FileNotFoundError: pass
        ttk.Checkbutton(form,text="????? ?? ??????",variable=autostart,command=startup).grid(row=16,columnspan=2)
        def launch(move=False):
            w.destroy()
            self.open_compact(move)
        ttk.Button(form,text="???? ?????? ??????",command=lambda:launch(True)).grid(row=17,column=0)
        ttk.Button(form,text="??? ????????",command=launch).grid(row=17,column=1)
        ttk.Button(form,text="????? PulsePC",command=self.close).grid(row=18,columnspan=2,pady=6)
    def start_command(self):
        return f'"{Path(sys.executable).with_name("pythonw.exe")}" "{BASE / "launch.pyw"}"'

    def monitor(self):
        return self.cfg["monitor"] if self.cfg["monitor"] in self.monitors else next(iter(self.monitors))

    def open_compact(self,move=False):
        if self.compact is not None:
            self.restore_full()
        self.dragging=move
        w=self.compact=tk.Toplevel(self.root)
        w.title("PulsePC Overlay")
        w.withdraw()
        w.overrideredirect(True)
        bg="#243347" if move else TRANSPARENT_COLOR
        w.configure(bg=bg)
        w.attributes("-transparentcolor",TRANSPARENT_COLOR)
        w.attributes("-topmost",True)
        w.attributes("-alpha",self.cfg["opacity"]/100)
        self.labels={}
        for k in self.cfg["visible"]:
            label=tk.Label(w,bg=bg,fg=self.cfg["colors"][k],font=("Consolas",self.cfg["font"],"bold"),bd=0)
            label.pack(side="left" if self.cfg["layout"]=="Horizontal" else "top",anchor="w",padx=3)
            self.labels[k]=label
        self.update_compact(self.last_data)
        w.deiconify()
        if move:
            def begin(e):
                self.grab=(e.x_root-w.winfo_rootx(),e.y_root-w.winfo_rooty())
            def drag(e):
                a,b,_,_=self.monitors[self.monitor()]
                self.cfg["offset"]=[e.x_root-self.grab[0]-a,e.y_root-self.grab[1]-b]
                self.place()
            def finish(e):
                self.save()
                self.open_compact()
            w.bind("<ButtonPress-1>",begin)
            w.bind("<B1-Motion>",drag)
            w.bind("<ButtonRelease-1>",finish)
        else:
            make_clickthrough(w)
        self.root.iconify()

    def place(self):
        w=self.compact
        w.update_idletasks()
        a,b,c,d=self.monitors[self.monitor()]
        width,height=w.winfo_reqwidth(),w.winfo_reqheight()
        corner=self.cfg["corner"].lower()
        x,y=self.cfg["offset"] or (c-a-width-12 if "right" in corner else 12,d-b-height-12 if "bottom" in corner else 12)
        x=a+max(0,min(x,c-a-width))
        y=b+max(0,min(y,d-b-height))
        w.geometry(f"{width}x{height}+{x}+{y}")

    def update_compact(self,data):
        if self.compact is None: return
        for key,label in self.labels.items():
            val=self.cards[key][0].cget("text")
            color=self.cfg["colors"][key]
            if self.cfg["smart"] and "TEMPERATURE" in key:
                try:
                    t=float(val.split()[0])
                    if t>=self.cfg["hot"]: color="#ff5555"
                    elif t>=self.cfg["warm"]: color="#ffbc50"
                except ValueError: pass
            name=KEYS[key] if self.cfg["compact"] else key
            label.configure(text=f"{name} {val}",fg=color)
        self.place()

def main():
    root = tk.Tk()
    CustomDashboard(root)
    root.mainloop()

if __name__ == "__main__":
    main()
