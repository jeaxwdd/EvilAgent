"""Siteye yeni kurulum dosyası konunca haber verir, kullanıcı isterse indirip kurar."""
import json
import re
import shutil
import subprocess
import threading
import time

import common
from common import DATA, ROOT, download

SITE = "https://jeaxtech.org"
DIR = DATA / "update"
found, pct, lock = {}, None, threading.Lock()  # pct: indirme sürüyorsa yüzdesi


def number(v):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def check():
    """build.txt yalnızca kurulum dosyasının içinde: proje klasöründeki kod kendini güncellemez."""
    mine = ROOT / "app" / "build.txt"
    if not mine.exists():
        return
    info = json.loads(download(SITE + "/update/evilagent.json", DIR / "info.json", tries=3).read_text(encoding="utf-8"))
    if number(info["version"]) > number(mine.read_text()) and re.fullmatch(r"[0-9a-f]{64}", info["sha256"]):
        found.update(info)


def watch():
    shutil.rmtree(DIR, ignore_errors=True)  # önceki güncellemenin kurulum dosyası
    while True:
        try:
            check()
        except Exception:  # internet yok ya da site kapalı: sonra yine bakılır
            pass
        time.sleep(6 * 3600)


def state():
    return {"pct": pct} if found else None


def install(blocked):
    """İndirir, süren iş bitince kurucuyu başlatır. Kurucu dosyaları yeniler ve programı yeniden açar."""
    global pct
    if not found or not lock.acquire(blocking=False):
        return False
    try:
        def progress(a, b):
            global pct
            pct = int(100 * a / b) if b else 0
        pct = 0
        exe = download(SITE + "/download/evilagent", DIR / f"EvilAgentSetup-{found['sha256'][:8]}.exe", found["sha256"], progress)
        while blocked():
            time.sleep(1)
        subprocess.Popen([str(exe), "/U", f"/D={ROOT}", f"/L={common.LANG}"], cwd=DIR)
        return True
    finally:
        pct = None
        lock.release()
