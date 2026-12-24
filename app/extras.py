"""Modelsiz küçük işler: hesap, hatırlatıcı, notlar, bilgisayar bilgisi, kapatma, pencere yerleşimi, tema, parlaklık, şans.

match(ileti) -> [(ad, "x:iş:değer")] ya da []. run(hedef) -> ("metin anahtarı", değer) ya da düz metin. Emin olunmayan her ileti modele kalır.
"""
import ast
import ctypes
import importlib
import operator
import os
import random
import re
import shutil
import socket
import subprocess
import threading
import time
from ctypes import wintypes

import kit
from common import DATA, NO_WINDOW, ram_gb, t

importlib.import_module("kit_more")  # komutlarını kit.SKILLS'e ekler
NOTES = DATA / "notes.txt"
_N = r"(?P<n>\d{1,4}|bir|iki|üç|dört|beş|on|on beş|yirmi|otuz|yarım|an?|one|two|five|ten|half an)"
_U = r"(?P<u>saniye|sn|dakika|dk|saat|seconds?|secs?|minutes?|mins?|hours?)"
NUMBERS = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "on": 10, "on beş": 15, "yirmi": 20, "otuz": 30, "yarım": .5, "a": 1, "an": 1, "one": 1, "two": 2, "five": 5, "ten": 10, "half an": .5}
REMIND = [re.compile(rf"^(?:bana )?{_N}\s*{_U}\s+(?:sonra|sonrasına|içinde)\s*(?:bana\s+)?(?P<m>.*?)\s*(?:diye\s+)?(?:hatırlat\w*|haber ver\w*|uyar\w*|alarm kur\w*)[\s.!?]*$", re.I),
          re.compile(rf"^(?:bana )?(?P<m>.+?)\s+(?:diye\s+)?{_N}\s*{_U}\s+sonra\s+(?:hatırlat\w*|haber ver\w*)[\s.!?]*$", re.I),
          re.compile(rf"^{_N}\s*{_U}(?:l[ıiuü]k)?\s*(?P<m>)(?:bir )?(?:zamanlayıcı|alarm|sayaç|geri sayım)\s*(?:kur|başlat|ayarla|koy)?[\s.!?]*$", re.I),
          re.compile(rf"^remind me in {_N}\s*{_U}(?: to (?P<m>.+?))?[\s.!?]*$", re.I), re.compile(rf"^remind me to (?P<m>.+?) in {_N}\s*{_U}[\s.!?]*$", re.I),
          re.compile(rf"^(?:set |start )?(?:a |an )?(?:timer|alarm) (?P<m>)(?:for )?{_N}\s*{_U}[\s.!?]*$", re.I), re.compile(rf"^(?:set |start )?(?:a )?(?P<m>){_N}[ -]{_U} timer[\s.!?]*$", re.I)]
CLOCK = [re.compile(r"^(?:bugün |yarın )?(?:saat )?(?P<h>\d{1,2})[:.](?P<mi>\d{2})\s*['’]?(?:da|de|ta|te)\s*(?:bana\s+)?(?P<m>.*?)\s*(?:diye\s+)?(?:hatırlat\w*|haber ver\w*|uyar\w*|alarm kur\w*)[\s.!?]*$", re.I),
         re.compile(r"^remind me at (?P<h>\d{1,2}):(?P<mi>\d{2})(?: to (?P<m>.+?))?[\s.!?]*$", re.I)]
NOTE = [re.compile(r"^(?:şunu |bunu )?(?:not al|not et|not ekle|take a note|add a note)\s*[:,]?\s+(?P<m>.+)$", re.I | re.S), re.compile(r"^(?P<m>.+?)\s+diye not (?:al|et)[\s.!?]*$", re.I | re.S)]
OFF = re.compile(rf"^(?:(?:bilgisayarı|pc'?yi)\s+)?(?:{_N}\s*{_U}\s+sonra\s+)?(?:(?:bilgisayarı|pc'?yi)\s+)?(?P<w>kapat|yeniden başlat)[\s.!?]*$|^(?P<e>shut ?down|restart|turn off) (?:the |my )?(?:computer|pc)(?: in (?P<n2>\d{{1,4}}) {_U.replace('<u>', '<u2>')})?[\s.!?]*$", re.I)
PLACE = [(r"(?P<w>.*?)(?:yi|i|u|ni|nu)? ?(?:sola|sol tarafa) (?:yasla|al|koy)|snap (?P<w2>.+?) (?:to the )?left", "left"), (r"(?P<w>.*?)(?:yi|i|u|ni|nu)? ?(?:saga|sag tarafa) (?:yasla|al|koy)|snap (?P<w2>.+?) (?:to the )?right", "right"),
         (r"(?P<w>pencereyi|.+? penceresini) (?:buyut|tam ekran yap)|maximize (?P<w2>.+)", "max"), (r"(?P<w>pencereyi|.+? penceresini) (?:kucult|simge durumuna kucult)|minimize (?P<w2>(?!all).+)", "min")]
ASK = [(r"(?:pil|sarj|batarya)(?:im|in)?(?: yuzde)?(?: ne kadar| kac| durumu| kac kaldi)(?: kaldi)?|(?:how much )?battery(?: level| left)?", "battery"),
       (r"(?:diskte|disk)(?: ne kadar)?(?: bos)? ?(?:yer)? (?:var|kaldi|ne kadar|durumu)|(?:how much )?(?:free )?disk space(?: is left)?", "disk"),
       (r"ram(?:in|im)? (?:ne kadar|kac|durumu)(?: dolu| gb| bos| kullaniliyor)*|(?:how much )?(?:ram|memory) (?:usage|is used|is free)", "ram"),
       (r"ip(?: adresim| adresi)? (?:ne|nedir|kac)|(?:what is|what s) my ip(?: address)?", "ip"), (r"(?:bilgisayar|pc) (?:ne zamandir|kac saattir) acik|uptime", "up"),
       (r"(?:yazi tura|yazi mi tura mi)(?: at)?|flip a coin", "coin"), (r"zar at|roll (?:a )?(?:dice|die)", "dice"),
       (r"(?:karanlik|koyu) (?:modu|temayi|moda) (?:ac|gec|yap)|(?:turn on |enable )?dark mode(?: on)?", "dark"), (r"(?:karanlik|koyu) (?:modu|temayi) kapat|(?:aydinlik|acik) (?:modu|temayi|moda) (?:ac|gec|yap)|(?:turn on |enable )?light mode|(?:turn off|disable) dark mode", "light"),
       (r"parlakligi (?:yuzde )?(?P<n>\d{1,3})(?: ?(?:e|a|ye|ya|i|u))? ?(?:yap|ayarla|getir|cikar|dusur)|set brightness to (?P<n2>\d{1,3})", "bright"),
       (r"notlar(?:im|imi|i)? ?(?:goster|oku|listele|neler)|show (?:my )?notes", "notes"),
       (r"(?:zamanlayici|hatirlatici|alarm)(?:lar)?(?:i|im|imi)? (?:iptal et|sil|kapat|durdur)|cancel (?:all )?(?:the |my )?(?:timers?|alarms?|reminders?)", "forget"),
       (r"(?:zamanlayici|hatirlatici|alarm)(?:lar)?(?:i|im|imi)? (?:goster|listele|neler)|show (?:my )?(?:timers?|reminders?)", "list"),
       (r"(?:bilgisayari )?kapatmayi iptal et|kapanmayi iptal et|cancel (?:the )?(?:shutdown|restart)", "stay")]
WORDS = [(r"\b(?:kaç|kac)(?:\s+(?:eder|yapar|ediyor|yapıyor))?\b|\b(?:eder|hesapla|calculate|compute)\b|\bwhat(?:'s| is)\b|=", " "), (r"(\d),(\d)", r"\1.\2"), (r"\b(?:artı|plus)\b", "+"), (r"\b(?:eksi|minus)\b", "-"),
         (r"\b(?:çarpı|kere|times)\b|×|(?<=\d)\s*x\s*(?=\d)", "*"), (r"\b(?:bölü|divided by)\b|÷", "/"), (r"\b(?:üzeri|üssü)\b|\^", "**")]
PERCENT = re.compile(r"^(?P<b>\d+(?:[.,]\d+)?)\s*['’]?\s*(?:n?[ıiuü]n)\s+(?:yüzde\s*|%\s*)(?P<p>\d+(?:[.,]\d+)?)\s*['’]?\s*(?:s?[ıiuü])\s*(?:kaç\w*|ne kadar|nedir|eder|kaç eder)?[\s.?=]*$|^(?:what(?:'s| is) )?(?P<p2>\d+(?:\.\d+)?)\s*(?:%|percent) of (?P<b2>\d+(?:\.\d+)?)[\s?=]*$", re.I)
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg, ast.UAdd: operator.pos}

_lock = threading.Lock()
timers = {}  # {numara: (Timer, bitiş zamanı, ileti)}


def number(x):
    return f"{round(x, 8):.10g}" if abs(x) < 1e10 else f"{x:.0f}" if abs(x) < 1e16 else f"{x:.6e}"


def calc(text):
    """Yalnızca sayı ve işleçten oluşan ileti: "12 artı 30 kaç". Değilse None."""
    if m := PERCENT.match(text):
        b, p = (float((m[x] or m[x + "2"]).replace(",", ".")) for x in "bp")
        return number(b * p / 100)
    s = text.lower().rstrip(" ?.!")
    if re.search(r"\d\.\d{3}(?!\d)|\d,\d{3}(?!\d)", s) or re.fullmatch(r"\s*\d+\s*([/.-])\s*\d+\s*\1\s*\d+\s*", s):  # 1.250 binlik mi ondalık mı belli değil; 24/12/2026 tarih
        return None
    if re.fullmatch(r"\d+[-/]\d+", s):  # 2024-2025, 3/4: hesap mı belli değil
        return None
    for a, b in WORDS:
        s = re.sub(a, b, s)
    s = s.strip()
    if len(s) > 80 or not re.fullmatch(r"[\d.\s+\-*/()]+", s) or not re.search(r"\d\s*\)*\s*[+\-*/]", s):
        return None

    def go(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
            return OPS[type(n.op)](go(n.operand))
        if isinstance(n, ast.BinOp):
            a, b = go(n.left), go(n.right)
            if isinstance(n.op, ast.Pow) and abs(b) <= 64 and abs(a) <= 1e4:
                return a ** b
            if type(n.op) in OPS:
                return OPS[type(n.op)](a, b)
        raise ValueError
    try:
        value = go(ast.parse(s, mode="eval").body)
        return number(value) if isinstance(value, (int, float)) else None
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError, RecursionError):
        return None


def seconds(n, u):
    n = NUMBERS.get(n.lower()) or float(n) if n.lower() in NUMBERS or n.isdigit() else 0
    return int(n * (1 if u.lower().startswith("s") and not u.lower().startswith("saat") else 3600 if u.lower().startswith(("saat", "h")) else 60))


def match(text, flat):
    text = " ".join(text.split())
    for p in NOTE:  # not içinde her şey geçebilir, önce o
        if m := p.match(text):
            return [(m["m"], "x:note:" + m["m"])]
    for p in REMIND:
        if m := p.match(text):
            s = seconds(m["n"], m["u"])
            return [(text, f"x:timer:{s}:{m['m'] or ''}")] if 0 < s <= 86400 else []
    for p in CLOCK:
        if (m := p.match(text)) and int(m["h"]) < 24 and int(m["mi"]) < 60:
            now = time.localtime()
            s = (int(m["h"]) - now.tm_hour) * 3600 + (int(m["mi"]) - now.tm_min) * 60 - now.tm_sec
            if text.lower().startswith("yarın"):
                return [(text, f"x:timer:{s + 86400}:{m['m'] or ''}")] if s <= 0 else []
            return [(text, f"x:timer:{s + 86400 * (s <= 0)}:{m['m'] or ''}")]
    if (m := OFF.match(text)) and re.search(r"bilgisayar|pc|computer", text, re.I):
        n, u = m["n"] or m["n2"], m["u"] or m["u2"]
        s = max(60, seconds(n, u)) if n else 60
        return [(text, f"x:off:{s}:{'r' if m['w'] and m['w'].lower().startswith('y') or m['e'] and m['e'].lower() == 'restart' else 's'}")] if s <= 86400 else []
    simple = flat(text)
    for p, what in ASK:
        if m := re.fullmatch(p, simple):
            d = m.groupdict()
            return [(text, f"x:{what}:{d.get('n') or d.get('n2') or ''}")]
    for p, what in PLACE:
        if m := re.fullmatch(p, simple):
            w = re.sub(r" ?(?:penceresini?|pencereyi|pencere|window|the|this)$", "", (m["w"] or m["w2"] or "").strip()).strip()
            import launch
            return [(text, f"x:place:{what}:{w}")] if not w or launch.windows_of(w) else []
    if (value := calc(text)) is not None:
        return [(text, "x:say:" + value)]
    if hit := kit.match(text):
        return [(text, "x:kit:" + "\x1f".join([hit[0], *hit[1]]))]
    return []


def needs_ok(target):
    """Onay isteyen iş için gösterilecek komut, yoksa boş."""
    _, what, arg = target.split(":", 2) if target.startswith("x:") else ("", "", "")
    s, _, kind = arg.partition(":")
    return f"shutdown /{kind} /t {s}" if what == "off" else kit.NEEDS_OK.get(arg, "") if what == "kit" else "/memory clear" if what == "memory" and s == "clear" else ""


def ring(key):
    with _lock:
        _, _, text = timers.pop(key, (0, 0, ""))
    box(text)


def box(text):
    ctypes.windll.user32.MessageBeep(0x40)
    ctypes.windll.user32.MessageBoxW(None, text or t("x_ring"), "Evil Agent", 0x40 | 0x40000 | 0x10000)  # bilgi, en üstte, öne gel


def windows():
    """Bizimki dışındaki açık pencereler, en öndeki başta."""
    u, found = ctypes.windll.user32, []
    dwm = ctypes.windll.dwmapi

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def each(hwnd, _):
        h, title, r, hidden = ctypes.c_void_p(hwnd), ctypes.create_unicode_buffer(100), wintypes.RECT(), wintypes.DWORD()
        u.GetWindowTextW(h, title, 100)
        dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(hidden), 4)  # başka masaüstünde ya da uykuda
        u.GetWindowRect(h, ctypes.byref(r))
        if title.value and title.value not in ("Evil Agent", "Program Manager") and u.IsWindowVisible(h) and not u.IsIconic(h) and not hidden.value \
                and r.right - r.left > 150 and not u.GetWindowLongW(h, -20) & 0x80:
            found.append(hwnd)
        return True
    u.EnumWindows(each, None)
    return found


def place(where, name):
    import launch
    found = launch.windows_of(name) if name else windows()
    if not found:
        raise ValueError("no such window is open")
    u, h, r = ctypes.windll.user32, ctypes.c_void_p(found[0]), wintypes.RECT()
    if where in ("max", "min"):
        u.ShowWindow(h, 3 if where == "max" else 6)
        return
    u.ShowWindow(h, 9)
    u.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)  # görev çubuğu dışındaki alan
    half = (r.right - r.left) // 2
    u.SetWindowPos(h, None, r.left + half * (where == "right"), r.top, half, r.bottom - r.top, 0x40)
    u.SetForegroundWindow(h)


def theme(dark):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
        for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(not dark))
    ctypes.windll.user32.SendMessageTimeoutW(ctypes.c_void_p(0xFFFF), 0x1A, 0, "ImmersiveColorSet", 2, 200, None)


def run(target):
    _, what, arg = target.split(":", 2)
    if what == "say":
        return arg
    if what == "memory":
        import memory
        return memory.run(*arg.split(":", 1))
    if what == "kit":
        name, *args = arg.split("\x1f")
        return kit.run(name, args)
    if what == "timer":
        s, _, text = arg.partition(":")
        with _lock:
            key = max(timers, default=0) + 1
            timer = threading.Timer(int(s), ring, (key,))
            timer.daemon = True
            timers[key] = (timer, time.time() + int(s), text)
            timer.start()
        return "x_timer", time.strftime("%H:%M:%S" if int(s) < 60 else "%H:%M", time.localtime(time.time() + int(s))) + (f" ({text})" if text else "")
    if what in ("forget", "list"):
        with _lock:
            have = sorted(timers.values(), key=lambda v: v[1])
            if what == "forget":
                for timer, _, _ in have:
                    timer.cancel()
                timers.clear()
        if not have:
            return "x_none", ""
        return "x_gone" if what == "forget" else "x_timer", ", ".join(time.strftime("%H:%M", time.localtime(at)) + (f" ({m})" if m else "") for _, at, m in have)
    if what == "note":
        DATA.mkdir(exist_ok=True)
        with NOTES.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%d.%m.%Y %H:%M  ") + " ".join(arg.split()) + "\n")
        return "x_noted", arg
    if what == "notes":
        lines = NOTES.read_text(encoding="utf-8").splitlines()[-30:] if NOTES.exists() else []
        return "\n".join("- " + x for x in lines) if lines else ("x_nonotes", "")
    if what in ("off", "stay"):
        s, _, kind = arg.partition(":")
        p = subprocess.run(["shutdown", "/a"] if what == "stay" else ["shutdown", f"/{kind}", "/t", s], capture_output=True, creationflags=NO_WINDOW, timeout=20)
        if what == "stay":
            return ("x_none", "") if p.returncode else ("x_stay", "")
        if p.returncode:
            raise ValueError("Windows refused: a shutdown is already planned or not allowed")
        return "x_off" if kind == "s" else "x_restart", time.strftime("%H:%M", time.localtime(time.time() + int(s)))
    if what == "place":
        return place(*arg.split(":", 1))
    if what in ("dark", "light"):
        return theme(what == "dark")
    if what == "bright":
        p = subprocess.run(["powershell.exe", "-NoProfile", "-Command", f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods -ErrorAction Stop).WmiSetBrightness(1,{min(int(arg), 100)})"],
                           capture_output=True, creationflags=NO_WINDOW, timeout=20)
        return ("x_nobright", "") if p.returncode else ("x_bright", f"{min(int(arg), 100)}%")
    if what == "battery":
        b = (ctypes.c_ubyte * 12)()
        ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(b))
        return ("x_nobatt", "") if b[1] & 128 or b[2] > 100 else f"{b[2]}%" + (" ⚡" if b[0] == 1 else "")
    if what == "disk":
        out = []
        for d in os.listdrives():
            if ctypes.windll.kernel32.GetDriveTypeW(d) == 3:  # yalnızca takılı diskler
                try:
                    u = shutil.disk_usage(d)
                except OSError:
                    continue
                out.append(f"{d[:2]} {u.free / 2**30:.0f} / {u.total / 2**30:.0f} GB")
        return "x_free", ", ".join(out)
    if what == "ram":
        total, free = ram_gb()
        return f"RAM: {total - free:.1f} / {total:.1f} GB"
    if what == "ip":
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            try:
                s.connect(("192.0.2.1", 9))  # paket gitmez, yalnızca hangi adresten çıkılacağı sorulur
                return s.getsockname()[0]
            except OSError:
                return "127.0.0.1"
    if what == "up":
        ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_ulonglong
        m = ctypes.windll.kernel32.GetTickCount64() // 60000
        return f"{m // 1440}d {m // 60 % 24}h {m % 60}m"
    if what == "coin":
        return random.choice([("x_heads", ""), ("x_tails", "")])
    if what == "dice":
        return str(random.randint(1, 6))
    raise ValueError("unknown command")
