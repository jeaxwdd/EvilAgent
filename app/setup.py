"""Kurulum penceresi. Her adım tekrar çalıştırılabilir: tamamlanmış iş atlanır."""
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

import common
import desk
import heretic_job
import tools
from common import (CATALOG, CPU_ONLY, DATA, DESKDIVE_SHA, DESKDIVE_TAG, DESKDIVE_URL, ENV_PY, LLAMA_DIR, LLAMA_SHA, LLAMA_TAG, LLAMA_URL, NO_WINDOW, ROOT, RUNTIME, Engine, Handler, Presence,
                    UserError, download, download_model, explain, gb, has_gpu, hf_command, local_open, log_error, message_box, model_path,
                    nvidia_vram_gb, open_window, partial_size, ram_gb, serve, single_instance, t)

presence = Presence()


def step(sid, title, weight, optional=False):
    return {"id": sid, "title": title, "weight": weight, "optional": optional, "status": "wait", "note": "", "pct": 0, "got": 0, "total": 0}


STEPS = [
    step("check", "s_check", 1),
    step("hf", "Hugging Face", 3, optional=True),
    step("engine", "s_engine", 4),
    step("model", CATALOG["gemma"]["label"], 62),
    step("desk", "DeskDive", 3, optional=True),
    step("heretic", "Heretic", 17, optional=True),
    step("shortcut", "s_shortcut", 1, optional=True),
    step("test", "s_test", 9),
]
state = {"phase": "idle", "error": "", "steps": STEPS, "reply": ""}
start_lock = threading.Lock()


def agent_open():
    try:
        with local_open(json.loads((DATA / "instance.json").read_text())["url"], timeout=2):
            return True
    except (OSError, ValueError, KeyError) as e:
        return getattr(e, "code", None) == 403


def do_check(say):
    if platform.machine().upper() != "AMD64" or sys.getwindowsversion().build < 17763:
        raise UserError(t("e_windows"))
    total, _ = ram_gb()
    if total < 7:
        raise UserError(t("e_ram", x=f"{total:.0f}"))
    if len(str(ROOT)) > 120:
        raise UserError(t("e_path"))
    if agent_open():
        raise UserError(t("e_agentopen"))
    fs = ctypes.create_unicode_buffer(32)
    ctypes.windll.kernel32.GetVolumeInformationW(ROOT.anchor, None, 0, None, None, None, fs, 32)
    if fs.value.upper() in ("FAT", "FAT32"):
        raise UserError(t("e_fat"))
    try:
        RUNTIME.mkdir(exist_ok=True)
        probe = RUNTIME / "probe.tmp"
        probe.write_text("x")
        probe.unlink()
    except OSError:
        raise UserError(t("e_write")) from None
    need = sum(0 if model_path(k).exists() else m["size"] - partial_size(k) for k, m in CATALOG.items()) + 1.5e9
    free = shutil.disk_usage(ROOT).free
    if free < need:
        raise UserError(t("e_space", a=gb(need), b=gb(free)))
    return t("n_ram", a=f"{total:.0f}", b=gb(free))


def do_hf(say):
    if hf_command():
        return t("n_have")
    say(t("n_installing"))
    heretic_job.uv(["pip", "install", "--python", ENV_PY, "huggingface_hub>=1.0"])
    if not hf_command():
        raise UserError(t("e_hf"))
    return t("n_installed")


def install_vcredist(say):
    say(t("n_vc"))
    exe = download("https://aka.ms/vs/17/release/vc_redist.x64.exe", RUNTIME / "vc_redist.x64.exe")
    ps = ("$s=Get-AuthenticodeSignature -LiteralPath $env:EA_EXE; if($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject "
          "-notmatch 'O=Microsoft Corporation'){exit 99}; try{$p=Start-Process -LiteralPath $env:EA_EXE -ArgumentList "
          "'/install','/passive','/norestart' -Verb RunAs -Wait -PassThru; exit $p.ExitCode}catch{exit 98}").replace(
              "Start-Process -LiteralPath", "Start-Process -FilePath")
    code = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps], env={**os.environ, "EA_EXE": str(exe)},
                          creationflags=NO_WINDOW).returncode
    exe.unlink(missing_ok=True)
    if code not in (0, 1638, 3010):
        key = {98: "e_vcadmin", 1602: "e_vcadmin", 1223: "e_vcadmin", 99: "e_badfile", 1618: "e_busy"}.get(code, "e_vc")
        raise UserError(t(key, x=code))


def do_engine(say):
    dlls = ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")
    if not all((Path(os.environ["SystemRoot"]) / "System32" / d).exists() for d in dlls):
        install_vcredist(say)
    mark = LLAMA_DIR / "ready.txt"
    if not (mark.exists() and mark.read_text() == LLAMA_TAG and (LLAMA_DIR / "llama-server.exe").exists()):
        z = download(LLAMA_URL, RUNTIME / "llama.zip", LLAMA_SHA, lambda a, b: say(t("n_downloading"), a, b))
        shutil.rmtree(LLAMA_DIR, ignore_errors=True)
        with zipfile.ZipFile(z) as f:
            f.extractall(LLAMA_DIR)
        z.unlink()
        mark.write_text(LLAMA_TAG)

    def opens():
        return subprocess.run([str(LLAMA_DIR / "llama-server.exe"), "--version"], capture_output=True, cwd=LLAMA_DIR,
                              creationflags=NO_WINDOW, timeout=120).returncode

    code = opens()
    if code in (0xC0000135, 0xC0000139, 0xC0000005):  # C++ bileşeni eksik ya da çok eski
        install_vcredist(say)
        code = opens()
    if code == 0xC000001D:
        raise UserError(t("e_cpu"))
    if code:
        mark.unlink(missing_ok=True)  # sıradaki deneme motoru baştan indirsin
        raise UserError(t("e_engine", x=f"{code:#x}"))
    CPU_ONLY.unlink(missing_ok=True)
    gpu = has_gpu()
    return t("n_gpu", x=gpu) if gpu else t("n_nogpu")


def do_model(say):
    whole, before = sum(m["size"] for m in CATALOG.values()), 0
    for k, m in CATALOG.items():  # önce dil modeli, sonra fotoğraf ve ekranı gören parça
        download_model(k, lambda text, a=0, b=0, before=before: say(text, before + a if b else 0, whole if b else 0))
        before += m["size"]
    return t("n_verified", x=gb(whole))


def do_desk(say):
    mark = desk.EXE.with_name("ready.txt")
    if not (desk.EXE.exists() and mark.exists() and mark.read_text() == DESKDIVE_TAG):
        z = download(DESKDIVE_URL, RUNTIME / "deskdive.zip", DESKDIVE_SHA, lambda a, b: say(t("n_downloading"), a, b))
        shutil.rmtree(desk.EXE.parent, ignore_errors=True)
        with zipfile.ZipFile(z) as f:  # lisans dosyaları programın yanında kalır
            f.extractall(desk.EXE.parent)
        z.unlink()
        mark.write_text(DESKDIVE_TAG)
    desk.install_skin()
    say(t("n_testing"))
    d = desk.Desk()
    try:
        d.look()
    except desk.Paused:
        pass  # kurulumda fareye dokunuldu: denetim çalışıyor
    except (ValueError, OSError) as e:
        mark.unlink(missing_ok=True)
        raise UserError(t("e_unknown", x=e)) from e
    finally:
        d.stop()
    return t("n_ready")


def do_heretic(say):
    need = 9e9 if nvidia_vram_gb() else 4e9
    if not heretic_job.ready() and shutil.disk_usage(ROOT).free < need:
        raise UserError(t("e_space", a=gb(need), b=gb(shutil.disk_usage(ROOT).free)))
    heretic_job.install(say)
    return t("n_ready")


def do_shortcut(say):
    if make_shortcut(tools._known_desktop() / "Evil Agent.lnk"):
        return t("n_desktop")
    # Klasör koruması masaüstüne yazmayı engelleyebiliyor
    if make_shortcut(Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Evil Agent.lnk"):
        return t("n_startmenu")
    raise UserError(t("e_shortcut"))


def make_shortcut(lnk):
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:EA_LNK);$s.TargetPath=$env:EA_PY;"
          "$s.Arguments='-E \"'+$env:EA_APP+'\"';$s.WorkingDirectory=$env:EA_DIR;$s.IconLocation=$env:EA_ICO;"
          "$s.Description='Evil Agent, JeaxTech / jeaxwd';$s.Save()")
    env = {**os.environ, "EA_LNK": str(lnk), "EA_PY": str(ENV_PY.with_name("pythonw.exe")), "EA_APP": str(ROOT / "app" / "agent.py"),
           "EA_DIR": str(ROOT), "EA_ICO": str(ROOT / "app" / "web" / "icon.ico")}
    p = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps], env=env, capture_output=True, creationflags=NO_WINDOW)
    return p.returncode == 0 and lnk.exists()


def do_test(say):
    gpu = has_gpu()
    try:
        return try_model(say)
    except (UserError, OSError):
        if not gpu:
            raise
        DATA.mkdir(exist_ok=True)
        CPU_ONLY.write_text("Ekran kartı denemede hata verdi. Sürücüyü güncelledikten sonra bu dosyayı sil.\n", encoding="utf-8")
        return t("n_gpufail", x=try_model(say))


def try_model(say):
    say(t("n_loading"))
    e = Engine()
    try:
        e.start(model_path("gemma"), heretic_job.adapter("gemma") if heretic_job.adapter("gemma").exists() else None)
        say(t("n_first"))
        t0 = time.monotonic()
        lang = common.I18N["english"][common.I18N["langs"].index(common.LANG)]
        text = "".join(x for x in e.chat([{"role": "system", "content": f"Reply in {lang} with one short sentence."},
                               {"role": "user", "content": "Are you ready?"}], max_tokens=40) if isinstance(x, str)).strip()
        if not text:
            raise UserError(t("e_noreply"))
        state["reply"] = text
        return t("n_replied", x=gb((time.monotonic() - t0) * 1e9))
    finally:
        e.stop()


def work():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # indirme sürerken bilgisayar uyumasın; iş parçacığı bitince kalkar
    state.update(phase="running", error="")
    for s in STEPS:
        if s["status"] == "done":
            continue
        s.update(status="run", note="", pct=0, got=0, total=0)

        def say(text, a=0, b=0, s=s):
            s["note"] = f"{text}, {gb(a)} / {gb(b)} GB" if b > 1e9 else text
            s["pct"] = a / b if b else s["pct"]
            s["got"], s["total"] = a, b
        try:
            s["note"] = globals()["do_" + s["id"]](say)
            s.update(status="done", pct=1)
        except Exception as e:
            if not isinstance(e, UserError):
                log_error(e)
            text = explain(e)
            if s["optional"]:  # sohbet onsuz da çalışır
                s.update(status="warn", note=text, pct=1)
                continue
            s.update(status="fail", note=text)
            state.update(phase="failed", error=text)
            return
    state["phase"] = "done"


def post_start(h, b):
    with start_lock:
        if state["phase"] != "running":
            state["phase"] = "running"
            for s in STEPS:
                if s["status"] in ("warn", "fail"):
                    s["status"] = "wait"
            threading.Thread(target=work, daemon=True).start()
    return {}


def title(s):
    return t(s["title"]) if s["title"] in common.I18N["text"] else s["title"]


def get_state(h, q):
    return {**state, "gb": 13, "steps": [{**x, "title": title(x)} for x in STEPS]}


def post_lang(h, b):
    if b.get("lang") in common.I18N["langs"] and state["phase"] != "running":
        common.set_lang(b["lang"])
    return common.get_text(h, b)


def stale():
    """Yeni sürüm başka bir motor, model ya da DeskDive istiyor mu?"""
    marks = {LLAMA_DIR / "ready.txt": LLAMA_TAG, desk.EXE.with_name("ready.txt"): DESKDIVE_TAG}
    return not all(common.model_ready(k) for k in CATALOG) or any(f.exists() and f.read_text() != tag for f, tag in marks.items())


def post_launch(h, b):
    subprocess.Popen([str(ENV_PY.with_name("pythonw.exe")), "-E", str(ROOT / "app" / "agent.py")], cwd=ROOT)
    return {}


class Setup(Handler):
    page = "setup.html"
    get_routes = {"/api/state": get_state, "/api/text": common.get_text}
    post_routes = {"/api/start": post_start, "/api/launch": post_launch, "/api/lang": post_lang, "/api/ping": presence.ping, "/api/bye": presence.bye}


if __name__ == "__main__":
    try:
        if not single_instance("EvilAgentSetup"):
            message_box(t("e_running"))
            sys.exit(1)
        DATA.mkdir(exist_ok=True)
        if "--update" in sys.argv and not stale():  # yalnızca kod değişti: kurulum ekranına gerek yok
            post_launch(None, None)
            sys.exit()
        srv = serve(Setup)
        if "--auto" in sys.argv:  # penceresiz kurulum ve test için
            work()
            for s in STEPS:
                print(f"{s['status']:5} {title(s)}: {s['note']}")
            print("reply:", state["reply"])
            sys.exit(state["phase"] != "done")
        open_window(srv.url, 1040, 780)
        presence.wait()
    except Exception as e:
        log_error(e)
        message_box(explain(e))
        sys.exit(1)
