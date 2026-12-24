"""Heretic kurulumu ve arka planda çalıştırılması (github.com/p-e-w/heretic, AGPL-3.0, ayrı süreçte)."""
import os
import re
import shutil
import subprocess
import threading
import time
import zipfile

from common import (ADAPTERS, CATALOG, CONVERTER, DATA, HERETIC_COMMIT, HERETIC_ENV, HERETIC_SRC, HERETIC_URL, LLAMA_SRC_URL,
                    LLAMA_TAG, NO_WINDOW, ROOT, RUNTIME, UV, UserError, bind_to_us, download, explain, kill_tree,
                    log_error, nvidia_vram_gb, ram_gb, t)

PY = HERETIC_ENV / "Scripts" / "python.exe"
LOCK = ROOT / "app" / "heretic-requirements.txt"
MARK = HERETIC_ENV / "ready.txt"
STAMP = f"{HERETIC_COMMIT} {LLAMA_TAG}"

# Gemma 4 E4B: tam hassasiyette RAM, NVIDIA belleği, 4 bit için RAM, asıl modelin indirme boyutu (GB)
NEED_RAM, NEED_VRAM, NEED_4BIT, BASE_GB = 40, 9, 15, 16


def ready():
    return MARK.exists() and MARK.read_text() == STAMP


def uv(args, tries=4):
    env = {**os.environ, "UV_CACHE_DIR": str(RUNTIME / "uv-cache"), "UV_PYTHON_INSTALL_DIR": str(RUNTIME / "python"),
           "UV_LINK_MODE": "copy", "UV_HTTP_TIMEOUT": "120", "UV_CONCURRENT_DOWNLOADS": "4", "UV_NO_CONFIG": "1"}
    env.pop("VIRTUAL_ENV", None)
    for i in range(tries):  # antivirüs taraması yeni dosyaları anlık kilitleyebiliyor, tekrar deneme bunu çözüyor
        env["UV_SYSTEM_CERTS"] = str(i % 2)  # HTTPS'i tarayan antivirüs ve kurum ağlarında gömülü sertifikalar yetmiyor
        p = subprocess.Popen([str(UV), *map(str, args)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                             encoding="utf-8", errors="replace", env=env, creationflags=NO_WINDOW)
        bind_to_us(p)  # kurulum penceresi kapanırsa arkada sürmesin
        err = p.communicate()[1]
        if p.returncode == 0:
            return
        DATA.mkdir(exist_ok=True)
        with open(DATA / "setup.log", "a", encoding="utf-8") as f:
            f.write(f"uv {args}\n{err}\n")
        time.sleep(3 * (i + 1))
    lines = [x for x in err.splitlines() if x.strip()]
    raise UserError(t("e_package", x=lines[-1].strip() if lines else "?") + " (data\\setup.log)")


def _extract(url, archive, dest, keep):
    """GitHub zip'inden yalnızca istenen dosyaları çıkarır, üst klasörü atar."""
    z = download(url, RUNTIME / archive)
    tmp = dest.with_name(dest.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(z) as f:
        for n in f.namelist():
            rel = n.partition("/")[2]
            if rel and not n.endswith("/") and ".." not in rel and re.match(keep, rel):
                out = tmp / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(f.read(n))
    shutil.rmtree(dest, ignore_errors=True)
    os.replace(tmp, dest)
    z.unlink()


def install(progress=lambda text: None):
    if ready():
        return
    progress(t("n_downloading"))
    _extract(HERETIC_URL, "heretic.zip", HERETIC_SRC, r"src/|config\.default\.toml|LICENSE|pyproject\.toml")
    version = re.search(r'^version = "(.+?)"', (HERETIC_SRC / "pyproject.toml").read_text(encoding="utf-8"), re.M)[1]
    info = HERETIC_SRC / "src" / f"heretic_llm-{version}.dist-info"  # derlemeden çalıştırmak için sürüm bilgisi
    info.mkdir()
    (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: heretic-llm\nVersion: {version}\n")
    progress(t("n_downloading"))
    _extract(LLAMA_SRC_URL, "llama-src.zip", CONVERTER, r"convert_lora_to_gguf\.py|conversion/|gguf-py/|LICENSE")
    if not PY.exists():
        progress(t("n_installingx", x="Python"))
        uv(["venv", "--clear", "--managed-python", "--python", "3.12", HERETIC_ENV])
    progress(t("n_installingx", x="PyTorch"))
    backend = "auto" if nvidia_vram_gb() else "cpu"
    uv(["pip", "install", "--python", PY, "--torch-backend", backend, "torch==2.16.0", "torchvision==0.29.2"])
    progress(t("n_installingx", x="Heretic"))
    uv(["pip", "install", "--python", PY, "--torch-backend", backend, "-r", LOCK])
    progress(t("n_testing"))
    p = subprocess.run([str(PY), "-c", "import heretic.main"], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=_env(), creationflags=NO_WINDOW, timeout=600)
    if p.returncode:
        raise UserError(t("e_package", x="Heretic: " + (p.stderr.strip().splitlines() or ["?"])[-1]))
    MARK.write_text(STAMP)
    shutil.rmtree(RUNTIME / "uv-cache", ignore_errors=True)  # paketler kopyalandı, önbellek yalnızca yer kaplar


def _env():
    return {**os.environ, "PYTHONPATH": str(HERETIC_SRC / "src"), "HERETIC_SRC": str(HERETIC_SRC), "PYTHONUTF8": "1",
            "PYTHONUNBUFFERED": "1", "HF_HOME": str(RUNTIME / "hf"), "HF_HUB_DISABLE_TELEMETRY": "1", "COLUMNS": "110",
            "HF_HUB_DISABLE_SYMLINKS_WARNING": "1", "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1", "DO_NOT_TRACK": "1"}


def adapter(key):
    """Kullanıcının ürettiği ek dosya, yoksa kurulumla gelen."""
    made, bundled = ADAPTERS / f"{key}.gguf", ROOT / "app" / f"heretic-{key}.gguf"
    return made if made.exists() or not bundled.exists() else bundled


def option():
    ram = ram_gb()[0]
    dev = "gpu" if nvidia_vram_gb() >= NEED_VRAM else "cpu" if ram >= NEED_RAM else "cpu4"  # sığmasa da kilitleme, yalnızca uyar
    return {"device": dev, "done": adapter("gemma").exists(), "size": BASE_GB, "heavy": dev == "cpu4" and ram < NEED_4BIT}


class Job:
    """Aynı anda tek iş: Heretic'i çalıştır, LoRA'yı GGUF'a çevir."""

    def __init__(self):
        self.lock = threading.Lock()
        self.proc = None
        self.state = {"running": False, "phase": "", "pct": 0, "error": "", "done": False}
        self.log = []
        self.cancelled = False

    def status(self):
        return {**self.state, "log": self.log[-60:]}

    def start(self, trials):
        trials = max(3, min(int(trials), 200))
        free = shutil.disk_usage(ROOT).free / 1e9
        cached = RUNTIME / "hf" / "hub" / ("models--" + CATALOG["gemma"]["base"].replace("/", "--"))
        if free < BASE_GB + 3 and not cached.exists():
            raise UserError(t("e_space", a=BASE_GB + 3, b=f"{free:.0f}"))
        with self.lock:
            if self.state["running"]:
                raise UserError(t("a_running"))
            self.state = {"running": True, "phase": t("n_loading"), "pct": 0, "error": "", "done": False}
        self.log, self.cancelled = [], False
        threading.Thread(target=self._guard, args=(trials, option()["device"]), daemon=True).start()

    def blocks_chat(self):
        return self.state["running"]

    def cancel(self):
        self.cancelled = True
        if self.proc:
            kill_tree(self.proc)

    def _phase(self, text, pct=None):
        self.state["phase"] = text
        if pct is not None:
            self.state["pct"] = pct

    def _run(self, args):
        if self.cancelled:
            raise UserError(t("e_cancel"))
        self.proc = subprocess.Popen([str(PY), *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, env=_env(), text=True, encoding="utf-8", errors="replace",
                                     creationflags=NO_WINDOW)
        bind_to_us(self.proc)
        with open(DATA / "heretic.log", "a", encoding="utf-8", buffering=1) as f:
            for line in self.proc.stdout:
                f.write(line)
                line = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", line).rstrip()
                if line and not re.search(r"\d+%\|", line):  # indirme çubukları ekranı doldurmasın
                    self.log = [*self.log[-199:], line[:300]]
                m = re.search(r"trial\s+(\d+)\s+of\s+(\d+)", line, re.I)
                if m:
                    self._phase(t("o_trial", a=m[1], b=m[2]), 10 + int(75 * (int(m[1]) - 1) / int(m[2])))
        code = self.proc.wait()
        if self.cancelled:
            raise UserError(t("e_cancel"))
        if code:
            tail = next((x for x in reversed(self.log) if re.search(r"error|exception|not saved", x, re.I)), f"code {code}")
            raise UserError(t("a_hfail", x=tail))

    def _guard(self, trials, dev):
        try:
            self._work(trials, dev)
            self.state.update(phase="", pct=100, done=True)
        except Exception as e:
            if not isinstance(e, UserError):
                log_error(e)
            self.state["error"] = explain(e)
        finally:
            self.proc = None
            self.state["running"] = False

    def _work(self, trials, dev):
        m, work = CATALOG["gemma"], DATA / "heretic" / f"gemma-{trials}-{dev}"
        DATA.mkdir(exist_ok=True)
        if not ready():
            install(self._phase)
        self._phase(t("n_loading"), 5)
        lora = work / "adapter"
        shutil.rmtree(lora, ignore_errors=True)
        self._run([ROOT / "app" / "heretic_run.py", m["base"], m["base_rev"], lora, work, trials, dev])
        self._phase(t("o_convert"), 88)
        ADAPTERS.mkdir(parents=True, exist_ok=True)
        tmp = ADAPTERS / "gemma.tmp"
        self._run([CONVERTER / "convert_lora_to_gguf.py", "--base-model-id", m["base"], "--outtype", "f16", "--outfile", tmp, lora])
        os.replace(tmp, ADAPTERS / "gemma.gguf")
