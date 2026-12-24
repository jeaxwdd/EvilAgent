"""Köşedeki Evil Agent kafasına çift tıklanınca kızar: üstüne kendi saydam penceremizi açıp canlandırmayı çizeriz.

DeskDive kafayı kendi çiziyor ve yeni yüz eklenemiyor. Üst üste kızdırıldıkça (10 sn içinde) daha çok öfkelenir.
"""
import ctypes
import math
import threading
import time
from ctypes import byref, c_float, c_int, c_uint, c_void_p, wintypes
from pathlib import Path

SKIN = Path(__file__).with_name("skin")
LONG = 1.7  # saniye


class Blend(ctypes.Structure):
    _fields_ = [("op", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("alpha", ctypes.c_ubyte), ("format", ctypes.c_ubyte)]


class Startup(ctypes.Structure):
    _fields_ = [("version", c_uint), ("debug", c_void_p), ("thread", c_int), ("codecs", c_int)]


def pose(t, level, calm=False):
    """t: 0-1 arası an. (büyüklük, yana kayma, eğim derecesi, bağırıyor mu). calm: Windows'ta canlandırmalar kapalı."""
    up, down = min(1, t / .1), max(0, (t - .82) / .18)
    size = 1 + (.12 + .08 * level) * up * (1 - down)
    if calm:
        return size, 0, 0, .3 < t < .8
    power = up * (1 - down) * (.6 + .4 * level)
    return size, math.sin(t * 95) * .035 * power, math.sin(t * 61) * 5 * power, .3 < t < .8


def puffs(t, level):
    """Kulaklardan çıkan duman (en öfkelisinde ateş): [(x, y, yarıçap, saydamlık)], kafanın ortasına göre, kafa boyunun oranı."""
    out = []
    for side in (-1, 1):
        for n in range(3 + 2 * level):
            age = t * 2.6 - .25 - n * .22
            if 0 < age < 1:
                out.append((side * (.36 + .32 * age), -.1 - .3 * age - .05 * (n % 2), .05 + .09 * age, 1 - age))
    return out


def head(pid):
    """DeskDive'ın köşedeki kafasının penceresi ve yeri ya da None."""
    u, found = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, c_void_p, c_void_p)
    def each(hwnd, _):
        h, p, r, cls = c_void_p(hwnd), wintypes.DWORD(), wintypes.RECT(), ctypes.create_unicode_buffer(40)
        u.GetWindowThreadProcessId(h, byref(p))
        if p.value == pid and u.IsWindowVisible(h) and u.GetWindowRect(h, byref(r)) and 40 < r.right - r.left < 600 and u.GetClassNameW(h, cls, 40) and cls.value == "DeskDive.Layer":
            found.append((hwnd, r))
        return True
    u.EnumWindows(each, None)
    return found[0] if found else None


def play(hwnd, r, level):
    """Canlandırmayı kafanın üstünde oynatır. Tıklamaları geçiren, odağı almayan bir pencere."""
    u, g, p = ctypes.windll.user32, ctypes.WinDLL("gdi32"), ctypes.WinDLL("gdiplus")
    for f in (u.CreateWindowExW, u.GetDC, g.CreateCompatibleDC, g.SelectObject):
        f.restype = c_void_p
    u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, c_int, c_int, c_int, c_int, c_void_p, c_void_p, c_void_p, c_void_p]
    side = r.right - r.left
    box = side * 2
    x, y = r.left - side // 2, r.top - side // 2
    still = wintypes.BOOL(True)
    u.SystemParametersInfoW(0x1042, 0, byref(still), 0)  # SPI_GETCLIENTAREAANIMATION
    token, faces = c_void_p(), []
    p.GdiplusStartup(byref(token), byref(Startup(1, None, 0, 0)), None)
    # LAYERED, TRANSPARENT, TOPMOST, TOOLWINDOW, NOACTIVATE
    win, screen = u.CreateWindowExW(0x80800A8 | 0x8000000, "Static", "", 0x80000000, x, y, box, box, None, None, None, None), u.GetDC(None)
    try:
        for name in ("angry", "rage"):
            im = c_void_p()
            if p.GdipLoadImageFromFile(ctypes.c_wchar_p(str(SKIN / f"{name}.png")), byref(im)):
                return
            faces.append(im)
        dc, start, shown = g.CreateCompatibleDC(c_void_p(screen)), time.monotonic(), False
        while (t := (time.monotonic() - start) / LONG) < 1:
            size, dx, turn, loud = pose(t, level, not still.value)
            bmp, gr, hbm, brush = c_void_p(), c_void_p(), c_void_p(), c_void_p()
            p.GdipCreateBitmapFromScan0(box, box, 0, 0xE200B, None, byref(bmp))  # PixelFormat32bppPARGB
            p.GdipGetImageGraphicsContext(bmp, byref(gr))
            p.GdipSetSmoothingMode(gr, 4)
            p.GdipSetInterpolationMode(gr, 7)
            p.GdipTranslateWorldTransform(gr, c_float(box / 2 + dx * side), c_float(box / 2), 0)
            for px, py, rad, alpha in puffs(t, level) if still.value else []:
                rgb = (0xFFB030 if alpha > .5 else 0xFF5A2A) if level == 2 else 0xF4E8F2
                p.GdipCreateSolidFill(c_uint(int(alpha * 210) << 24 | rgb), byref(brush))
                p.GdipFillEllipse(gr, brush, *(c_float(v * side) for v in (px - rad, py - rad, 2 * rad, 2 * rad)))
                p.GdipDeleteBrush(brush)
            p.GdipRotateWorldTransform(gr, c_float(turn), 0)
            half = side * size / 2
            p.GdipDrawImageRect(gr, faces[loud], *(c_float(v) for v in (-half, -half, 2 * half, 2 * half)))
            p.GdipCreateHBITMAPFromBitmap(bmp, byref(hbm), 0)
            old = g.SelectObject(c_void_p(dc), hbm)
            u.UpdateLayeredWindow(c_void_p(win), c_void_p(screen), byref(wintypes.POINT(x, y)), byref(wintypes.SIZE(box, box)), c_void_p(dc), byref(wintypes.POINT(0, 0)), 0, byref(Blend(0, 0, 255, 1)), 2)
            g.SelectObject(c_void_p(dc), c_void_p(old))
            g.DeleteObject(hbm)
            p.GdipDeleteGraphics(gr)
            p.GdipDisposeImage(bmp)
            if not shown:
                u.ShowWindow(c_void_p(win), 8)
                u.ShowWindow(c_void_p(hwnd), 0)  # asıl kafa altta görünmesin
                shown = True
            msg = wintypes.MSG()
            while u.PeekMessageW(byref(msg), None, 0, 0, 1):
                u.DispatchMessageW(byref(msg))
            time.sleep(.012)
        g.DeleteDC(c_void_p(dc))
    finally:
        u.ShowWindow(c_void_p(hwnd), 8)
        u.DestroyWindow(c_void_p(win))
        u.ReleaseDC(None, c_void_p(screen))
        for im in faces:
            p.GdipDisposeImage(im)
        p.GdiplusShutdown(token)


def watch(proc):
    """DeskDive açık kaldıkça kafaya çift tıklamayı bekler. Fareyi yalnızca okur, tıklamayı engellemez."""
    u = ctypes.windll.user32
    u.SetThreadDpiAwarenessContext(c_void_p(-4))
    u.GetAsyncKeyState.restype = ctypes.c_short
    was, last, level, angry = False, -9.0, 0, -99.0
    while proc.poll() is None:
        down = u.GetAsyncKeyState(1) < 0
        if down and not was:
            now, at, spot = time.monotonic(), wintypes.POINT(), head(proc.pid)
            u.GetCursorPos(byref(at))
            if spot and u.PtInRect(byref(spot[1]), at):
                if now - last <= u.GetDoubleClickTime() / 1000:
                    level = min(level + 1, 2) if now - angry < 10 else 0
                    play(*spot, level)
                    last, angry = -9.0, time.monotonic()
                else:
                    last = now
            else:
                last = -9.0
        was = down
        time.sleep(.015)


def start(proc):
    threading.Thread(target=watch, args=(proc,), daemon=True).start()
