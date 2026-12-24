"""kit.py'nin ikinci bölümü: dosyalar, bakım, pencereler, hesap, yapılacaklar. Kurallar aynı: Windows'un kendi parçaları, yönetici izni gerekmez."""
import base64
import ctypes
import datetime as dt
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
import threading
import time
import winreg
import zipfile
from ctypes import wintypes
from pathlib import Path

import kit
from common import DATA, NO_WINDOW, save_json
from kit import _X, P, changed, folder, k32, norm, num, shell, show, skill, u32

for f, res, args in ((u32.GetDC, P, [P]), (u32.ReleaseDC, ctypes.c_int, [P, P]), (u32.FindWindowW, P, [ctypes.c_wchar_p, ctypes.c_wchar_p]), (u32.FindWindowExW, P, [P, P, ctypes.c_wchar_p, ctypes.c_wchar_p]),
                     (u32.SetWindowLongW, ctypes.c_long, [P, ctypes.c_int, ctypes.c_long]), (u32.IsHungAppWindow, wintypes.BOOL, [P])):
    f.restype, f.argtypes = res, args

FOLDERS = {"mas": kit.DESK, "des": kit.DESK, "ind": kit.LOADS, "dow": kit.LOADS, "bel": "FDD39AD0-238F-46AF-ADB4-6C85480369C7", "doc": "FDD39AD0-238F-46AF-ADB4-6C85480369C7", "res": "33E28130-4E1E-4676-835A-98395C3BC3BB",
           "pic": "33E28130-4E1E-4676-835A-98395C3BC3BB", "vid": "18989B1D-99B5-455B-841C-AB7C74E4DDFC"}
SKIP = {"node_modules", ".git", "__pycache__", "venv", ".venv", "appdata", "$recycle.bin"}
HALF = (".crdownload", ".part", ".partial", ".tmp", ".download")


def walk(root, end):
    """Klasördeki dosyalar (DirEntry). end: en geç bitiş anı. Bulutta duran dosyalar atlanır: okumak indirtir."""
    todo = [root]
    while todo and time.monotonic() < end:
        try:
            items = list(os.scandir(todo.pop()))
        except OSError:
            continue
        for i in items:
            try:
                if i.is_dir(follow_symlinks=False):
                    if i.name.lower() not in SKIP and not i.is_junction():
                        todo.append(i.path)
                elif not i.stat(follow_symlinks=False).st_file_attributes & 0x401000:  # OFFLINE, RECALL_ON_DATA_ACCESS
                    yield i
            except OSError:
                continue


def mine():
    return [folder(FOLDERS[x]) for x in ("mas", "ind", "bel", "res", "vid")]


def size(n):
    return f"{n / 2**30:.1f} GB" if n >= 2**30 else f"{n / 2**20:.0f} MB" if n >= 2**20 else f"{n / 1024:.0f} KB"


def free_name(path):
    """Üzerine yazmamak için: ad doluysa "ad (2)"."""
    out, n = path, 2
    while out.exists():
        out, n = path.with_name(f"{path.stem} ({n}){path.suffix}"), n + 1
    return out


def select(path):
    subprocess.Popen(f'explorer /select,"{path}"')


# --- dosyalar --------------------------------------------------------------------

@skill("find_file", r"(.{2,40}?) (?:adli|isimli|adindaki|isimindeki) (?:dosya(?:yi|mi)?) (?:bul|ara|nerede)", r"(?:dosya bul|find file) ?:? (.{2,40})", r"find (?:the |my |a )?file (?:called|named) (.{2,40})")
def find_file(what):
    end, want = time.monotonic() + 6, norm(what)
    found = [i for root in mine() for i in walk(root, end) if want in norm(i.name)]
    if not found:
        return "x_none", ""
    found.sort(key=lambda i: (norm(os.path.splitext(i.name)[0]) != want, -i.stat().st_mtime))
    select(found[0].path)
    return "\n".join(f"- `{i.path}`" for i in found[:8])


@skill("big_files", r"(?:en )?buyuk dosyalar(?:i|im|imi)?(?: (?:bul|goster|listele|neler|hangileri))?", r"(?:show |find )?(?:my )?(?:biggest|largest) files")
def big_files():
    end = time.monotonic() + 8
    found = sorted(((i.stat().st_size, i.path) for root in mine() for i in walk(root, end)), reverse=True)[:8]
    return "\n".join(f"- {size(n)}: `{p}`" for n, p in found) or ("x_none", "")


_F = r"(indirilenler|masaustu|belgeler|resimler|videolar)(?:im)?(?: klasoru)?"
_FE = r"(downloads|desktop|documents|pictures|videos)"


@skill("folder_size", rf"{_F}(?:nun|n)? (?:kac gb|kac mb|boyutu(?: (?:ne|kac))?|ne kadar yer kapliyor)", rf"how big is (?:my |the )?{_FE}(?: folder)?")
def folder_size(where):
    sizes = [i.stat().st_size for i in walk(folder(FOLDERS[norm(where)[:3]]), time.monotonic() + 10)]
    return "x_files_size", f"{len(sizes)} / {size(sum(sizes))}"


@skill("today_files", r"bugun (?:indirdiklerim|indirilenler|indirdigim dosyalar)(?:i)?(?: (?:goster|neler|listele))?", r"(?:show |list )?(?:today's downloads|what did i download today)")
def today_files():
    day = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
    files = [x for x in folder(kit.LOADS).iterdir() if x.name.lower() != "desktop.ini" and x.stat().st_ctime >= day]
    return "\n".join("- " + x.name for x in sorted(files, key=lambda x: -x.stat().st_ctime)[:20]) or ("x_none", "")


@skill("dupes", r"(?:ayni|kopya|cift|yinelenen) dosyalar(?:i|im|imi)?(?: (?:bul|goster|listele))?", r"(?:find |show )?(?:my )?duplicate files")
def dupes():
    end, sizes, same = time.monotonic() + 12, {}, {}
    for root in mine():
        for i in walk(root, end):
            if (n := i.stat().st_size) > 1024:
                sizes.setdefault(n, []).append(i.path)
    for n, paths in sorted(sizes.items(), reverse=True):  # çok yer kaplayandan başla
        for p in paths if len(paths) > 1 else []:
            if time.monotonic() > end:
                break
            try:
                with open(p, "rb") as f:
                    same.setdefault((n, hashlib.file_digest(f, "blake2b").digest()), []).append(p)
            except OSError:
                continue
    rows = [f"{size(n)}\n" + "\n".join(f"- `{p}`" for p in g[:4]) for (n, _), g in same.items() if len(g) > 1]
    return "\n\n".join(rows[:6]) or ("x_none", "")


GROUPS = {("Pictures", "Resimler"): "jpg jpeg png gif webp bmp heic svg ico psd", ("Videos", "Videolar"): "mp4 mkv mov avi webm wmv", ("Music", "Müzik"): "mp3 wav flac ogg m4a aac", ("Archives", "Arşivler"): "zip rar 7z tar gz iso",
          ("Programs", "Programlar"): "exe msi apk jar bat", ("Documents", "Belgeler"): "pdf doc docx txt rtf odt xls xlsx csv ppt pptx md epub"}
TIDY = DATA / "tidy.json"


@skill("tidy", r"indirilenler(?:i|imi)?(?: klasorunu)? (?:duzenle|topla|toparla|ayikla)", r"(?:tidy|organi[sz]e|sort)(?: up)? (?:my |the )?downloads(?: folder)?")
def tidy():
    root, moved = folder(kit.LOADS), []
    kinds = {"." + e: names[kit.lang == 1] for names, exts in GROUPS.items() for e in exts.split()}
    try:
        for f in list(root.iterdir()):
            kind = kinds.get(f.suffix.lower())
            if not kind or not f.is_file() or f.suffix.lower() in HALF:
                continue
            to = free_name(root / kind / f.name)
            to.parent.mkdir(exist_ok=True)
            try:
                f.rename(to)
            except OSError:  # açık dosya yerinde kalsın
                continue
            moved.append([str(f), str(to)])
    finally:
        if moved:
            save_json(TIDY, moved)
    return ("x_moved", str(len(moved))) if moved else ("x_none", "")


@skill("tidy_undo", r"(?:indirilenleri )?duzenlemeyi geri al", r"undo (?:the )?(?:tidy|tidying|organi[sz]ing)(?: up)?")
def tidy_undo():
    if not TIDY.exists():
        return "x_none", ""
    n = 0
    for old, new in reversed(json.loads(TIDY.read_text(encoding="utf-8"))):
        if os.path.exists(new) and not os.path.exists(old):
            os.rename(new, old)
            n += 1
            try:
                os.rmdir(os.path.dirname(new))  # yalnızca boş kaldıysa silinir
            except OSError:
                pass
    TIDY.unlink()
    return "x_moved", str(n)


@skill("unzip", r"(?:en )?son (?:indirilen |indirdigim )?(?:zip|arsiv)(?:'?i|'?ini| dosyasini)? (?:cikar|ac|ayikla)", r"(?:unzip|extract) (?:the |my )?(?:last|latest) (?:zip|download)(?: file)?")
def unzip():
    files = [x for x in folder(kit.LOADS).iterdir() if x.suffix.lower() == ".zip"]
    if not files:
        return "x_none", ""
    f = max(files, key=lambda x: x.stat().st_ctime)
    with zipfile.ZipFile(f) as z:
        if sum(i.file_size for i in z.infolist()) > shutil.disk_usage(f.parent).free - 2**30:
            raise ValueError("not enough disk space")
        to = free_name(f.with_name(f.stem))
        z.extractall(to)
    select(to)
    return "x_saved", str(to)


@skill("zip", r"masaustundeki (.{1,60}?)(?: klasorunu|'?(?:i|u|yi|yu)) (?:ziple|sikistir|zip yap)", r"(?:zip|compress) (?:the )?(.{1,60}?) (?:folder )?on (?:my |the )?desktop")
def zip_folder(what):
    root, want = folder(kit.DESK), norm(what).strip("'\" ")
    if not (src := next((x for x in root.iterdir() if x.is_dir() and norm(x.name) == want), None)):
        raise ValueError("there is no such folder on the desktop")
    to = free_name(root / (src.name + ".zip"))
    shutil.make_archive(str(to.with_suffix("")), "zip", root, src.name)
    return "x_saved", to.name


@skill("new_text", r"masaustu(?:ne|nde)? (.{1,60}?) (?:adinda|adli|isimli|isminde) (?:bir )?(?:metin|txt|yazi|not) dosyasi (?:olustur|ac|yap)", r"(?:make|create) a (?:text|txt) file (?:called|named) (.{1,60}?) on (?:my |the )?desktop")
def new_text(what):
    name = kit.safe_name(what)
    to = free_name(folder(kit.DESK) / (name if name.lower().endswith(".txt") else name + ".txt"))
    to.touch()
    os.startfile(to)
    return "x_saved", to.name


@skill("wallpaper", r"(?:en )?son (?:indirilen|indirdigim) (?:resmi|fotografi|gorseli) (?:duvar kagidi|arka plan|masaustu resmi) yap", r"(?:set|use) (?:the |my )?(?:last|latest) (?:downloaded )?(?:picture|image|photo) as (?:my |the )?(?:wallpaper|background)")
def wallpaper():
    files = [x for x in folder(kit.LOADS).iterdir() if x.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp")]
    if not files:
        return "x_none", ""
    f = max(files, key=lambda x: x.stat().st_ctime)
    if not u32.SystemParametersInfoW(20, 0, ctypes.c_wchar_p(str(f)), 3):
        raise ValueError("Windows could not set this picture")
    return f.name


# --- bilgisayar ve bakım -----------------------------------------------------------

def values(root, path, view=0):
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ | view) as k:
            return [winreg.EnumValue(k, i)[:2] for i in range(winreg.QueryInfoKey(k)[1])]
    except OSError:
        return []


@skill("programs", r"(?:kac program (?:kurulu|yuklu)|(?:kurulu|yuklu) program sayisi)(?: var)?", r"how many (?:programs|apps) (?:are|do i have) installed")
def programs():
    names, path = set(), r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    for root, view in ((winreg.HKEY_LOCAL_MACHINE, 0x100), (winreg.HKEY_LOCAL_MACHINE, 0x200), (winreg.HKEY_CURRENT_USER, 0)):
        try:
            with winreg.OpenKey(root, path, 0, winreg.KEY_READ | view) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    d = dict(values(k, winreg.EnumKey(k, i)))
                    if d.get("DisplayName") and not d.get("SystemComponent") and not d.get("ParentKeyName"):
                        names.add(d["DisplayName"])
        except OSError:
            continue
    return str(len(names))


@skill("startup", r"(?:acilista|baslangicta) (?:baslayan|acilan|calisan) (?:programlar|uygulamalar)(?:i)?(?: (?:goster|neler|listele))?", r"(?:show |list )?(?:my )?startup (?:programs|apps)")
def startup():
    run, ok, out = r"Software\Microsoft\Windows\CurrentVersion\Run", r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved", set()
    off = {n for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE) for sub in ("Run", "Run32", "StartupFolder") for n, v in values(root, rf"{ok}\{sub}") if isinstance(v, bytes) and v[:1] and v[0] & 1}  # Görev Yöneticisi'nde kapatılmış
    for root, view in ((winreg.HKEY_CURRENT_USER, 0), (winreg.HKEY_LOCAL_MACHINE, 0x100), (winreg.HKEY_LOCAL_MACHINE, 0x200)):
        out |= {n for n, _ in values(root, run, view) if n and n not in off}
    for guid in ("B97D20BB-F46A-4C97-BA10-5E3608430854", "82A5EA35-D9CD-47C5-9629-E15D2F714E6E"):
        d = folder(guid)
        out |= {f.stem for f in d.glob("*") if f.name.lower() != "desktop.ini" and f.name not in off} if d.name.lower() != Path.home().name.lower() and d.is_dir() else set()
    return "\n".join("- " + n for n in sorted(out, key=norm)) or ("x_none", "")


@skill("boot", r"(?:bilgisayar|pc)(?:im)? (?:en son )?ne zaman (?:acildi|baslatildi)", r"when did (?:my |the )?(?:pc|computer) (?:last )?(?:start|boot)")
def boot():
    k32.GetTickCount64.restype = ctypes.c_ulonglong
    at = dt.datetime.now() - dt.timedelta(milliseconds=k32.GetTickCount64())
    return f"{kit.written(at.date())}, {at:%H:%M}"


@skill("cpu_hogs", r"(?:en cok|cok) (?:islemci|cpu) (?:yiyen|kullanan|harcayan)(?: (?:ne|programlar|program|uygulamalar))?|islemciyi (?:ne|kim) (?:yoruyor|kullaniyor)", r"what(?:'s| is) using (?:my )?(?:cpu|processor)|top cpu (?:apps|programs)")
def cpu_hogs():
    def read():
        ids, got, out = (wintypes.DWORD * 4096)(), wintypes.DWORD(), {}
        k32.K32EnumProcesses(ids, ctypes.sizeof(ids), ctypes.byref(got))
        for pid in ids[:got.value // 4]:
            if not pid or not (h := k32.OpenProcess(0x1000, False, pid)):
                continue
            path, n, t = ctypes.create_unicode_buffer(520), wintypes.DWORD(520), [ctypes.c_ulonglong() for _ in range(4)]
            if k32.QueryFullProcessImageNameW(P(h), 0, path, ctypes.byref(n)) and k32.GetProcessTimes(P(h), *map(ctypes.byref, t)):
                out[pid] = (Path(path.value).stem, t[2].value + t[3].value)
            k32.CloseHandle(h)
        return out
    a, t0 = read(), time.perf_counter()
    time.sleep(.7)
    b, passed, used = read(), (time.perf_counter() - t0) * 1e7 * os.cpu_count(), {}
    for pid, (stem, t) in b.items():
        if pid in a and a[pid][0] == stem:
            used[stem] = used.get(stem, 0) + t - a[pid][1]
    return "\n".join(f"- {s}: {100 * v / passed:.1f}%" for s, v in sorted(used.items(), key=lambda x: -x[1])[:6] if v) or ("x_none", "")


def command(*args, wait=20):
    return subprocess.run(args, capture_output=True, creationflags=NO_WINDOW, timeout=wait)


@skill("wifi", r"hangi (?:wifi'?(?:a|ye|ya)?|wi-fi'?(?:a|ye|ya)?|aga|kablosuz aga) bagliyim|(?:wifi|wi-fi)(?:min|nin)? (?:adi|ismi)(?: (?:ne|nedir))?", r"(?:what|which) (?:wifi|wi-fi|network) am i (?:on|connected to)|wi-?fi name")
def wifi():
    m = re.search(r"^\s*SSID\s*:\s*(.+?)\s*$", command("netsh", "wlan", "show", "interfaces").stdout.decode("oem", "replace"), re.M)
    return m[1] if m else ("x_none", "")


@skill("ping", r"ping(?:im|imi)? (?:kac|at|olc|test et|ne kadar)|internet gecikmesi(?: kac)?", r"(?:what(?:'s| is) )?my ping|ping test|test (?:my )?ping")
def ping():
    found = re.findall(r"[=<]\s*(\d+)\s*(?:ms|мс|毫秒)", command("ping", "-n", "3", "-w", "1500", "1.1.1.1").stdout.decode("oem", "replace"))
    return f"{found[-1]} ms" if found else ("x_none", "")  # son sayı ortalama


@skill("dns", r"dns(?: onbellegini|'?i|'?yi)? (?:temizle|sifirla|bosalt)", r"(?:flush|clear) (?:the |my )?dns(?: cache)?")
def dns():
    if command("ipconfig", "/flushdns").returncode:
        raise ValueError("Windows could not clear the DNS cache")


@skill("usb", r"(?:takili |bagli )?(?:usb|flash)(?: bellek(?:ler|im)?| disk(?:ler)?)? (?:takili mi|var mi|ne kadar dolu|goster|neler)", r"(?:show |list )?(?:my )?usb drives")
def usb():
    out = []
    for d in os.listdrives():
        if k32.GetDriveTypeW(d) == 2:
            try:
                u, label = shutil.disk_usage(d), ctypes.create_unicode_buffer(64)
            except OSError:  # boş kart yuvası
                continue
            k32.GetVolumeInformationW(d, label, 64, None, None, None, None, 0)
            out.append(f"- {d[:2]} {label.value} {size(u.free)} / {size(u.total)}")
    return "\n".join(out) or ("x_none", "")


def old_temp():
    """İki günden eski geçici dosyalar: yenisini çalışan bir program kullanıyor olabilir."""
    limit, todo = time.time() - 2 * 86400, [tempfile.gettempdir()]
    while todo:
        try:
            items = list(os.scandir(todo.pop()))
        except OSError:
            continue
        for i in items:
            try:
                s = i.stat(follow_symlinks=False)  # Windows bunu listeyle birlikte verir, dosya başına ek okuma olmaz
                if i.is_junction() or i.is_symlink():
                    continue
                if i.is_dir(follow_symlinks=False):
                    todo.append(i.path)
                elif max(s.st_mtime, s.st_birthtime) < limit:
                    yield i.path, s.st_size
            except OSError:
                continue


@skill("temp_size", r"(?:gecici|temp) dosyalar(?:im)? (?:ne kadar(?: yer kapliyor)?|kac gb|kac mb)", r"how big are (?:my |the )?temp(?:orary)? files")
def temp_size():
    found = [n for _, n in old_temp()]
    return "x_files_size", f"{len(found)} / {size(sum(found))}"


@skill("temp_clean", r"(?:gecici|temp) dosyalar(?:i|imi)? (?:temizle|sil)", r"(?:clean|clear|delete) (?:my |the )?temp(?:orary)? files")
def temp_clean():
    freed = 0
    for p, n in old_temp():
        try:
            os.unlink(p)
            freed += n
        except OSError:  # kullanımda
            continue
    return "x_freed", size(freed)


# --- Windows ve pencereler ----------------------------------------------------------

@skill("frozen", r"(?:donan|donmus|yanit vermeyen|takilan) (?:programlar|program|uygulamalar|pencereler)(?:i)?(?: (?:goster|hangisi|hangileri|var mi|bul))?", r"(?:show |which )?(?:frozen|hung|not responding) (?:apps|programs|windows)")
def frozen():
    import extras
    out = []
    for h in extras.windows():
        if u32.IsHungAppWindow(P(h)):
            b = ctypes.create_unicode_buffer(120)
            u32.GetWindowTextW(P(h), b, 120)
            out.append("- " + b.value)
    return "\n".join(out) or ("x_none", "")


@skill("explorer", r"(?:gorev cubugunu|dosya gezginini|explorer'?i) yeniden baslat", r"restart (?:the )?(?:explorer|taskbar|file explorer)")
def explorer():
    command("taskkill", "/f", "/im", "explorer.exe")
    time.sleep(1.5)
    if not u32.FindWindowW("Shell_TrayWnd", None):  # Windows çoğu zaman kendi başlatır
        subprocess.Popen([os.path.join(os.environ["SystemRoot"], "explorer.exe")])


class Bar(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("hwnd", P), ("msg", wintypes.UINT), ("edge", wintypes.UINT), ("rc", wintypes.RECT), ("state", wintypes.LPARAM)]


def taskbar(state=None):
    b = Bar(ctypes.sizeof(Bar), u32.FindWindowW("Shell_TrayWnd", None), 0, 0, wintypes.RECT(), state or 0)
    return shell.SHAppBarMessage(4 if state is None else 10, ctypes.byref(b))


@skill("bar_hide", r"gorev cubugunu (?:otomatik )?gizle", r"(?:auto ?-?hide|hide) (?:the |my )?taskbar")
def bar_hide():
    taskbar(1)


@skill("bar_show", r"gorev cubugunu (?:goster|sabitle|geri getir)", r"show (?:the |my )?taskbar")
def bar_show():
    taskbar(2)


def icons(on):
    top, view = u32.FindWindowW("Progman", None), None
    view = u32.FindWindowExW(top, None, "SHELLDLL_DefView", None)
    top = None
    while not view and (top := u32.FindWindowExW(None, top, "WorkerW", None)):  # duvar kağıdı gösterisi açıksa burada durur
        view = u32.FindWindowExW(top, None, "SHELLDLL_DefView", None)
    grid_ = u32.FindWindowExW(view, None, "SysListView32", None) if view else None
    if not grid_:
        raise ValueError("the desktop was not found")
    if bool(u32.GetWindowLongW(grid_, -16) & 0x10000000) != on:
        u32.SendMessageTimeoutW(P(view), 0x111, P(0x7402), None, 2, 1000, None)


@skill("icons_hide", r"masaustu (?:simgelerini|ikonlarini) (?:gizle|kapat)", r"hide (?:the |my )?desktop icons")
def icons_hide():
    icons(False)


@skill("icons_show", r"masaustu (?:simgelerini|ikonlarini) (?:goster|ac|geri getir)", r"show (?:the |my )?desktop icons")
def icons_show():
    icons(True)


_glass = set()


@skill("glass", r"(?:bu )?pencereyi (?:saydam|seffaf)(?:lastir)?(?: yap)?", r"make (?:the |this )?window (?:transparent|see-through)")
def glass():
    h = kit.front()[0]
    _glass.add(h)
    u32.SetWindowLongW(P(h), -20, u32.GetWindowLongW(h, -20) | 0x80000)
    u32.SetLayeredWindowAttributes(P(h), 0, 200, 2)


@skill("solid", r"(?:pencerenin )?(?:saydamligi|saydamligini|seffafligi|seffafligini) (?:kaldir|kapat)", r"(?:remove|turn off) (?:the )?(?:window )?transparency")
def solid():
    if not _glass:
        return "x_none", ""
    while _glass:
        h = _glass.pop()
        u32.SetLayeredWindowAttributes(P(h), 0, 255, 2)
        u32.SetWindowLongW(P(h), -20, u32.GetWindowLongW(h, -20) & ~0x80000)


@skill("grid", r"(?:pencereleri|dort pencereyi|ekrani) (?:dorde|4'?e) bol|(?:4|dort) pencereyi (?:diz|yerlestir)", r"(?:put )?(?:windows in (?:a )?grid|four windows in (?:a )?grid)")
def grid():
    found, a = kit.front()[:4], kit.area()
    w, h = (a.right - a.left) // 2, (a.bottom - a.top) // 2
    for i, x in enumerate(found):
        u32.ShowWindow(P(x), 9)
        u32.SetWindowPos(P(x), None, a.left + w * (i % 2), a.top + h * (i // 2), w, h, 0x14)


@skill("pixel", r"(?:farenin|imlecin) (?:altindaki|ustundeki|oldugu yerdeki) renk(?: (?:ne|kodu|nedir))?", r"(?:what )?colou?r (?:is )?under (?:the |my )?(?:mouse|cursor)")
def pixel():
    p = wintypes.POINT()
    u32.GetCursorPos(ctypes.byref(p))
    dc = u32.GetDC(None)
    c = ctypes.windll.gdi32.GetPixel(P(dc), p.x, p.y) & 0xFFFFFFFF
    u32.ReleaseDC(None, dc)
    if c == 0xFFFFFFFF:
        raise ValueError("this point cannot be read")
    r, g, b = c & 255, c >> 8 & 255, c >> 16 & 255
    return f"#{r:02X}{g:02X}{b:02X}  rgb({r}, {g}, {b})"


@skill("mouse", r"(?:fare|mouse) hizini (\d{1,2})(?: ?(?:e|a|ye|ya))? ?(?:yap|ayarla|getir)", r"set (?:the |my )?mouse speed to (\d{1,2})")
def mouse(n):
    n = min(20, max(1, int(n)))
    u32.SystemParametersInfoW(0x71, 0, P(n), 3)
    return f"{n} / 20"


# --- hesap ------------------------------------------------------------------------

@skill("factors", r"(\d{1,12})(?:'?[a-z]{0,3})? (?:asal )?carpanlar(?:i|ina ayir|ini bul|i ne|i neler)", r"(?:prime )?factors of (\d{1,12})")
def factors(n):
    n, out, i = int(n), [], 2
    if n < 2:
        raise ValueError("the number must be greater than 1")
    while i * i <= n:
        while n % i == 0:
            out.append(i)
            n //= i
        i += 1
    out += [n] if n > 1 else []
    return " × ".join(f"{p}^{out.count(p)}" if out.count(p) > 1 else str(p) for p in dict.fromkeys(out))


@skill("solve", r"([\dx.,+\-*^² ]+=[\dx.,+\-*^² ]+?) ?(?:coz|denklemini coz|cozumu|x kac)?", r"solve ([\dx.,+\-*^² ]+=[\dx.,+\-*^² ]+)")
def solve(text):
    """ax² + bx + c = 0, eşitliğin iki yanında terim olabilir."""
    c = [0.0, 0.0, 0.0]
    for sign, side in zip((1, -1), re.sub(r"[ *]", "", norm(text)).replace("²", "^2").replace(",", ".").split("="), strict=True):
        if re.sub(r"[+-]?(?:\d+(?:\.\d+)?)?x(?:\^2)?(?=[+-]|$)|[+-]?\d+(?:\.\d+)?(?=[+-]|$)", "", side) or not side:
            raise ValueError("this equation is not supported")
        for s, k, x, sq in re.findall(r"([+-]?)(\d+(?:\.\d+)?)?(x)?(\^2)?(?=[+-]|$)", side):
            if k or x:
                c[2 if sq else 1 if x else 0] += sign * (-1 if s == "-" else 1) * float(k or 1)
    c0, b, a = c
    if not a and not b:
        raise ValueError("there is no x to solve for")
    if not a:
        return "x = " + show(-c0 / b + 0.0)
    d = b * b - 4 * a * c0
    if d < 0:
        return "x_noroot", ""
    return ", ".join(f"x = {show(v + 0.0)}" for v in sorted({(-b - math.sqrt(d)) / (2 * a), (-b + math.sqrt(d)) / (2 * a)}))


@skill("simplify", r"(\d{1,15}) ?/ ?(\d{1,15})(?:'?[a-z]{0,3})? (?:kesrini )?sadelestir", r"simplify (\d{1,15}) ?/ ?(\d{1,15})")
def simplify(a, b):
    a, b = int(a), int(b)
    if not b:
        raise ValueError("cannot divide by zero")
    g = math.gcd(a, b)
    return f"{a // g}/{b // g}" if b != g else str(a // g)


@skill("change", rf"({_X})(?:'?[dt][ae]n) ({_X})(?:'?[a-z]{{0,2}})? (?:cikti|dustu|artti|indi|yukseldi)?,? ?yuzde kac(?: (?:artti|azaldi|degisti|zam|indirim|dustu))?", rf"percent(?:age)? change from ({_X}) to ({_X})")
def change(a, b):
    return f"{100 * (num(b) - num(a)) / num(a):+.2f}%"


@skill("loan", rf"({_X}) ?(?:tl|lira)?(?: kredi)? (\d{{1,3}}) ay(?:da|lik)? (?:aylik )?(?:yuzde |%)({_X}) faiz(?:le|li)?(?: (?:taksit|aylik ne kadar|kredi|taksidi))*(?: kac(?: tl)?| ne kadar)?", rf"loan (?:of )?({_X}) (?:for |over )?(\d{{1,3}}) months at ({_X})%(?: (?:a|per) month)?")
def loan(total, months, rate):
    p, n, r = num(total), int(months), num(rate) / 100
    if not n:
        raise ValueError("the number of months must be at least 1")
    pay = p * r / (1 - (1 + r) ** -n) if r else p / n
    return "x_loan", f"{pay:.2f} ({n} x = {pay * n:.2f})"


ONES = (["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"], ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"])
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"], ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
BIG = ["", "thousand", "million", "billion", "trillion"], ["", "bin", "milyon", "milyar", "trilyon"]


def spell(n, tr):
    def three(x):
        h, r = divmod(x, 100)
        if tr:
            return [ONES[1][h] * (h > 1), "yüz" * (h > 0), TENS[1][r // 10], ONES[1][r % 10]]
        return [f"{ONES[0][h]} hundred" if h else "", *([ONES[0][r]] if r < 20 else ["-".join(filter(None, (TENS[0][r // 10], ONES[0][r % 10])))])]
    out, i = [], 0
    while n:
        n, x = divmod(n, 1000)
        if x:
            out = [*([] if tr and i == 1 and x == 1 else three(x)), BIG[tr][i], *out]  # "bir bin" denmez
        i += 1
    return " ".join(filter(None, out)) or ("sıfır" if tr else "zero")


@skill("words", r"(\d{1,15})(?:'?[a-z]{0,3})? (yaziyla|okunusu|nasil okunur)(?: (?:yaz|ne|nedir))?", r"(\d{1,15}) in words")
def words(n, tr=""):
    return spell(int(n), int(bool(tr)))


# --- yazı -------------------------------------------------------------------------

@skill("b64", r"base64(?:'?e)? (?:yap|cevir|kodla) ?: ?(.+)", r"(?:base64 encode|encode base64) ?: ?(.+)")
def b64(text):
    return "`" + base64.b64encode(text.encode()).decode() + "`"


@skill("unb64", r"base64(?:'?u)? (?:coz|ac) ?: ?([\w+/=\-]+)", r"(?:base64 decode|decode base64) ?: ?([\w+/=\-]+)")
def unb64(text):
    return base64.urlsafe_b64decode(text.rstrip("=").replace("+", "-").replace("/", "_") + "=" * (-len(text.rstrip("=")) % 4)).decode()


@skill("clip_json", r"(?:panodaki |kopyaladigim )?json(?:'?u|'?i)? (?:duzenle|duzelt|bicimlendir)", r"(?:format|tidy) (?:the )?(?:clipboard )?json")
def clip_json():
    return changed(lambda s: json.dumps(json.loads(s), ensure_ascii=False, indent=2))


@skill("clip_image", r"(?:panodaki|kopyaladigim) (?:resmi|goruntuyu|fotografi) (?:kaydet|dosyaya kaydet)", r"save (?:the )?(?:copied image|image in (?:my |the )?clipboard|clipboard image)")
def clip_image():
    to = free_name(folder(FOLDERS["res"]) / f"{time.strftime('%Y-%m-%d %H.%M.%S')}.png")
    script = "$i = Get-Clipboard -Format Image; if (!$i) { exit 3 }; $i.Save($env:EA_TO, [Drawing.Imaging.ImageFormat]::Png)"
    p = subprocess.run(["powershell.exe", "-NoProfile", "-STA", "-Command", "Add-Type -AssemblyName System.Drawing; " + script], capture_output=True, creationflags=NO_WINDOW, timeout=20, env={**os.environ, "EA_TO": str(to)})
    if p.returncode == 3 or not to.exists():
        return "x_none", ""
    select(to)
    return "x_saved", str(to)


# --- zaman ve liste ------------------------------------------------------------------

@skill("hours", r"(\d{1,2})[:.](\d\d) (?:ile|ve|-) (\d{1,2})[:.](\d\d) arasi(?:nda)?(?: kac saat| ne kadar)?", r"(?:time|hours) between (\d{1,2}):(\d\d) and (\d{1,2}):(\d\d)")
def hours(a, b, c, d):
    if max(int(a), int(c)) > 24 or max(int(b), int(d)) > 59:
        raise ValueError("not a time of day")
    m = (int(c) * 60 + int(d) - int(a) * 60 - int(b)) % 1440  # gece yarısını geçebilir
    return f"{m // 60}:{m % 60:02}"


@skill("weekend", r"(?:hafta ?sonuna|cumartesiye) (?:kac gun|ne kadar) (?:kaldi|var)", r"(?:how many )?days (?:until|till|to) (?:the )?weekend")
def weekend():
    return "x_days", str(max(0, 5 - dt.date.today().weekday()))


@skill("pomodoro", r"pomodoro(?:yu)?(?: (?:baslat|kur|ac))?", r"start (?:a )?pomodoro")
def pomodoro():
    import extras
    return extras.run("x:timer:1500:Pomodoro")


@skill("every", r"her (\d{1,3}) (dakika|saat)(?:da|de|te|ta)?(?: bir)? (?:bana )?(.{1,100}?) (?:diye )?(?:hatirlat|uyar|haber ver)", r"remind me every (\d{1,3}) (minutes?|hours?) to (.{1,100}?)")
def every(n, unit, text):
    import extras
    s = int(n) * (3600 if norm(unit)[0] in "sh" else 60)
    if not s:
        raise ValueError("the interval must be at least 1 minute")
    with extras._lock:
        key = max(extras.timers, default=0) + 1

    def arm():
        timer = threading.Timer(s, tick)
        timer.daemon = True
        extras.timers[key] = (timer, time.time() + s, text)
        timer.start()

    def tick():
        extras.box(text)  # kapatılmadan yenisi sayılmaz, pencereler üst üste binmez
        with extras._lock:
            if key in extras.timers:  # bu arada iptal edilmiş olabilir
                arm()
    with extras._lock:
        arm()
    return "x_timer", time.strftime("%H:%M", time.localtime(time.time() + s)) + f" ({text})"


TODO = DATA / "todo.json"


def todos():
    try:
        return [str(x) for x in json.loads(TODO.read_text(encoding="utf-8"))]
    except (OSError, ValueError, TypeError):
        return []


@skill("todo_add", r"yapilacak(?:lara|lar listesine)?(?: ekle)? ?: ?(.{1,200})", r"(?:add (?:a )?(?:todo|task)|todo|to-do) ?: ?(.{1,200})")
def todo_add(text):
    DATA.mkdir(exist_ok=True)
    save_json(TODO, [*todos(), " ".join(text.split())][-200:])
    return "x_noted", text


@skill("todo", r"yapilacaklar(?:im|imi|i|(?: listesi)(?:ni)?)?(?: (?:goster|neler|listele))?", r"(?:show )?(?:my )?(?:to-?dos?(?: list)?|tasks)")
def todo():
    return "\n".join(f"{i}. {x}" for i, x in enumerate(todos(), 1)) or ("x_none", "")


@skill("todo_done", r"yapilacak (\d{1,3})(?:'?[a-z]{0,3})? (?:bitti|tamam|sil|tamamlandi|yapildi)", r"(?:todo|task) (\d{1,3}) (?:is )?done")
def todo_done(n):
    have = todos()
    if not 0 < int(n) <= len(have):
        raise ValueError("there is no such item")
    done = have.pop(int(n) - 1)
    save_json(TODO, have)
    return "x_done", done


@skill("yes_no", r"evet mi,? hayir mi", r"yes or no")
def yes_no():
    return random.choice(["x_yes", "x_no"]), ""


kit.NEEDS_OK |= {"tidy": "Move-Item Downloads\\*.* (Pictures, Videos, Music, Documents...)", "temp_clean": "Remove-Item $env:TEMP\\* (older than 2 days)", "explorer": "Stop-Process -Name explorer; Start-Process explorer"}


@skill("discord_dm", r"(?:discord|dc)(?:'?(?:d?a|un|taki|daki))? ?(?:gir |ac |uygulamasini ac )?(?:ve |sonra |oradan |sonrasinda )?(?:dm|direkt mesaj|ozel mesaj)(?:'?[a-z]*)(?: (?:kismina|bolumune|yerine|kutusuna|sayfasina))? (?:gir|ac|git|gec)", r"open (?:my )?discord (?:dms?|direct messages)|open (?:my )?(?:dms?|direct messages) (?:on|in) discord")
def discord_dm():
    os.startfile("discord://-/channels/@me")
