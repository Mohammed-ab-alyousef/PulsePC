"""Windows text-only HUD and a dedicated global-hotkey message thread."""
import ctypes
from ctypes import wintypes
import os
import queue
import threading

HOTKEY_ID = 0x5050
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
TRANSPARENT_COLOR = "#010203"


class GlobalHotkey:
    def __init__(self):
        self.events = queue.SimpleQueue()
        self.ready = threading.Event()
        self.registered = False
        self.thread_id = None
        self.thread = None
        if os.name == "nt":
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()
            self.ready.wait(1)

    def run(self):
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        user32.RegisterHotKey.restype = wintypes.BOOL
        user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        user32.GetMessageW.restype = ctypes.c_int
        kernel32.GetCurrentThreadId.restype = wintypes.DWORD
        self.thread_id = kernel32.GetCurrentThreadId()
        # Ctrl + Shift + P, no repeated activations while a key is held down.
        self.registered = bool(user32.RegisterHotKey(None, HOTKEY_ID, 0x0002 | 0x0004 | 0x4000, ord("P")))
        self.ready.set()
        if not self.registered:
            return
        message = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                if message.message == WM_HOTKEY and message.wParam == HOTKEY_ID:
                    self.events.put("toggle")
        finally:
            user32.UnregisterHotKey(None, HOTKEY_ID)
            self.registered = False

    def poll(self):
        try:
            return self.events.get_nowait()
        except queue.Empty:
            return None

    def close(self):
        if self.thread and self.thread.is_alive() and self.thread_id:
            ctypes.windll.user32.PostThreadMessageW(self.thread_id, WM_QUIT, 0, 0)
            self.thread.join(timeout=1)


def make_clickthrough(window):
    """Apply styles only to our HUD, preserving its other extended styles."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    get_style = user32.GetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8 else user32.GetWindowLongW
    set_style = user32.SetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8 else user32.SetWindowLongW
    get_style.argtypes = [wintypes.HWND, ctypes.c_int]
    get_style.restype = ctypes.c_ssize_t
    set_style.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    set_style.restype = ctypes.c_ssize_t
    hwnd = user32.GetAncestor(window.winfo_id(), 2) or window.winfo_id()
    style = get_style(hwnd, -20)
    ctypes.set_last_error(0)
    set_style(hwnd, -20, style | 0x00080000 | 0x00000020 | 0x08000000 | 0x00000080)
    if ctypes.get_last_error():
        raise ctypes.WinError(ctypes.get_last_error())
    return hwnd
