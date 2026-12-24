"""Kurulum ve ajanın ortak parçaları: yollar, donanım, indirme, llama-server, yerel web sunucusu."""
import ctypes
import hashlib
import http.client
import json
import os
import queue
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
import zlib
import zipfile
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "app" / "web"
RUNTIME = ROOT / "runtime"
MODELS = ROOT / "models"
DATA = ROOT / "data"
LLAMA_DIR = RUNTIME / "llama"
ADAPTERS = MODELS / "heretic"
HERETIC_ENV = RUNTIME / "heretic-env"
HERETIC_SRC = RUNTIME / "heretic-src"
CONVERTER = RUNTIME / "converter"
ENV_PY = RUNTIME / "env" / "Scripts" / "python.exe"
UV = RUNTIME / "uv.exe"
CPU_ONLY = DATA / "cpu-only.txt"  # ekran kartı denemede çöktüyse kurulum bunu yazar
NO_WINDOW = subprocess.CREATE_NO_WINDOW

# Bilgisayardaki başka Python/PowerShell 7 kurulumlarının ayarları bizimkini bozmasın
for _k in ("PYTHONHOME", "PYTHONPATH", "PSModulePath", "HF_HUB_OFFLINE", "HF_ENDPOINT"):
    os.environ.pop(_k, None)
# Vekil sunuculu ağlarda urllib 127.0.0.1 isteğini de vekile yolluyor
local_open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

LLAMA_TAG = "b13665"
LLAMA_URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_TAG}/llama-{LLAMA_TAG}-bin-win-vulkan-x64.zip"
LLAMA_SHA = "c34fe372c6ff1917e379fdc6a6a1577e1fd833064efb4731f43ce807aa79ebd0"
LLAMA_SRC_URL = f"https://codeload.github.com/ggml-org/llama.cpp/zip/refs/tags/{LLAMA_TAG}"
HERETIC_COMMIT = "cd315cbceb0232755a1e4402ac42a5ffb10398e1"
HERETIC_URL = f"https://codeload.github.com/p-e-w/heretic/zip/{HERETIC_COMMIT}"


_GEMMA = {"repo": "unsloth/gemma-4-E4B-it-GGUF", "rev": "bfc15c382204943c3a8fff0c750b94ae2364d7a3"}
VERSION = "1.2"
CATALOG = {
    "gemma": {**_GEMMA, "label": "Evil Agent", "file": "gemma-4-E4B-it-Q4_K_M.gguf", "size": 4977171584,
              "sha": "85a896a047553e842f25297ee5b031d64ff30147d9c4af17b1e4b394cd1fab87",
              "base": "google/gemma-4-E4B-it", "base_rev": "4ecc2ba63bcac23ba4a767fc87025b1450f84c9c"},
    # Fotoğrafları ve ekranı gören parça
    "vision": {**_GEMMA, "label": "Evil Agent", "file": "mmproj-F16.gguf", "size": 990372672,
               "sha": "ddf46c21d7078e95338cfc22306b19b276a29a5ad089023449dd54d4b6170a51"},
}

DESKDIVE_TAG = "v0.4.2"
DESKDIVE_URL = f"https://github.com/lymvista/DeskDive/releases/download/{DESKDIVE_TAG}/deskdive-x86_64-pc-windows-msvc.zip"
DESKDIVE_SHA = "1f327ca41c5c63f5c1246e41d80a4d2813bb3d4949fbf4a8949c67f90bc01003"


class UserError(Exception):
    """Kullanıcıya olduğu gibi gösterilecek hata."""


# Kurulumda seçilen dil yalnızca kurulumundur: program İngilizce açılır, dili Ayarlar'dan değişir
LANG_FILE = DATA / ("setup-lang.txt" if Path(sys.argv[0]).name == "setup.py" else "lang.txt")
# Program açıkken dosyaları güncellenirse eski yazılarla yeni sayfa karışmasın: sayfalar da yazılar gibi bir kez okunur
PAGES = {f.name: f.read_bytes() for f in WEB.iterdir() if f.is_file()}
STAMP = f"{zlib.crc32(b''.join(f.read_bytes() for f in sorted((ROOT / 'app').glob('*.py'))) + b''.join(PAGES[n] for n in sorted(PAGES))):08x}"
I18N = json.loads((WEB / "i18n.json").read_text(encoding="utf-8"))
try:
    LANG = LANG_FILE.read_text(encoding="utf-8").strip()
except OSError:
    LANG = "en"
if LANG not in I18N["langs"]:
    LANG = "en"


def set_lang(lang):
    global LANG
    LANG = lang
    DATA.mkdir(exist_ok=True)
    LANG_FILE.write_text(lang, encoding="utf-8")


def get_text(h, q):
    return {"lang": LANG, "langs": dict(zip(I18N["langs"], I18N["names"])), "text": {k: t(k) for k in I18N["text"]}}


def t(key, **kw):
    text = I18N["text"][key][I18N["langs"].index(LANG)]
    for k, v in kw.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def gb(n):
    text = f"{n / 1e9:.1f}"
    return text if LANG in ("en", "zh", "ja") else text.replace(".", ",")


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def explain(e):
    """Beklenen Windows ve ağ hatalarını ne yapılacağını söyleyen metne çevirir."""
    if isinstance(e, UserError):
        return str(e)
    code = getattr(e, "winerror", None)
    key = {225: "e_av", 226: "e_av", 1260: "e_policy", 4551: "e_policy", 32: "e_locked", 33: "e_locked", 1455: "e_memory"}.get(code)
    if not key:
        key = ("e_disk" if getattr(e, "errno", None) == 28 else
               "e_access" if isinstance(e, PermissionError) else
               "e_cert" if "CERTIFICATE_VERIFY_FAILED" in str(e) else
               "e_badfile" if isinstance(e, zipfile.BadZipFile) else
               "e_slow" if isinstance(e, subprocess.TimeoutExpired) else "e_unknown")
    return t(key, x=e)


# --- donanım -----------------------------------------------------------------

class _MemStatus(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD)] + [
        (n, ctypes.c_ulonglong) for n in ("total", "avail", "tpage", "apage", "tvirt", "avirt", "aext")]


def ram_gb():
    s = _MemStatus(dwLength=ctypes.sizeof(_MemStatus))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.total / 2**30, s.avail / 2**30


def nvidia_vram_gb():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return 0
    try:
        out = subprocess.run([exe, "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=15, creationflags=NO_WINDOW).stdout
        return max((int(x) for x in re.findall(r"^\d+", out, re.M)), default=0) / 1024
    except (OSError, subprocess.TimeoutExpired):
        return 0


# --- indirme -----------------------------------------------------------------

def sha256_file(path, progress=None):
    h, done, total = hashlib.sha256(), 0, path.stat().st_size
    with open(path, "rb") as f:
        while chunk := f.read(8 << 20):
            h.update(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    return h.hexdigest()


def move(src, dst):
    """Antivirüs yeni dosyayı birkaç saniye kilitleyebiliyor."""
    for i in range(20):
        try:
            return os.replace(src, dst)
        except PermissionError:
            if i == 19:
                raise
            time.sleep(0.5)


def _curl(url, part, progress):
    """Windows'un kendi curl'ü: Python'un tanımadığı kök sertifikaları Windows'a sorar."""
    exe = Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"
    p = subprocess.Popen([str(exe), "-sSfL", "-C", "-", "--connect-timeout", "30", "--speed-limit", "1", "--speed-time", "60",
                          "-o", str(part), url], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NO_WINDOW)
    bind_to_us(p)
    while p.poll() is None:
        if progress and part.exists():
            progress(part.stat().st_size, 0)
        time.sleep(0.5)
    if p.returncode == 33:  # sunucu kaldığı yerden sürdüremiyor
        part.unlink(missing_ok=True)
    if p.returncode:
        raise OSError(p.stderr.read().decode("utf-8", "replace").strip() or f"curl {p.returncode}")


def download(url, dest, sha=None, progress=None, tries=8):
    """Kaldığı yerden devam eden, yeniden deneyen indirme. sha verilirse doğrular."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    last = None
    for attempt in range(tries):
        if attempt:
            time.sleep(min(2 ** attempt, 20))
        try:
            if attempt >= 4 or isinstance(getattr(last, "reason", last), ssl.SSLError):
                _curl(url, part, progress)
                if sha and sha256_file(part) != sha:
                    part.unlink()
                    last = UserError(t("e_badfile"))
                    continue
                move(part, dest)
                return dest
            have = part.stat().st_size if part.exists() else 0
            headers = {"User-Agent": "local-agent-setup"}
            if have:
                headers["Range"] = f"bytes={have}-"
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                if have and r.status != 206:
                    have = 0
                length = r.headers.get("Content-Length")
                total = have + int(length) if length else 0
                with open(part, "ab" if have else "wb") as f:
                    while chunk := r.read(1 << 20):
                        f.write(chunk)
                        have += len(chunk)
                        if progress:
                            progress(have, total)
            if total and have != total:
                raise OSError("bağlantı yarıda kesildi")
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 416:
                part.unlink(missing_ok=True)
            continue
        except OSError as e:
            last = e
            if getattr(e, "errno", None) == 28:
                raise UserError(t("e_disk")) from e
            continue
        if sha and sha256_file(part) != sha:
            part.unlink()
            last = UserError(t("e_badfile"))
            continue
        move(part, dest)
        return dest
    if isinstance(last, UserError) or "CERTIFICATE_VERIFY_FAILED" in str(last):
        raise UserError(explain(last))
    host = url.split("/")[2]
    raise UserError(f"{t('e_net', x=host)} ({dest.name}: {last})")


def hf_command():
    """Çalışan `hf` aracını bulur: önce bilgisayardaki, sonra bizim kurduğumuz."""
    for exe in (shutil.which("hf"), str(ENV_PY.with_name("hf.exe"))):
        if exe and Path(exe).exists():
            try:
                if subprocess.run([exe, "version"], capture_output=True, timeout=60, creationflags=NO_WINDOW).returncode == 0:
                    return exe
            except (OSError, subprocess.TimeoutExpired):
                pass
    return None


def model_path(key):
    return MODELS / CATALOG[key]["file"]


def model_ready(key):
    p, m = model_path(key), CATALOG[key]
    mark = p.with_suffix(".ok")
    return p.exists() and p.stat().st_size == m["size"] and mark.exists() and mark.read_text() == m["sha"]


def partial_size(key):
    """Yarım kalmış indirmenin diskte zaten kapladığı yer."""
    files = [*(MODELS / ".cache" / "huggingface" / "download").glob(f"*{CATALOG[key]['sha']}*.incomplete"),
             model_path(key).with_name(model_path(key).name + ".part")]
    return max((f.stat().st_size for f in files if f.exists()), default=0)


def download_model(key, progress, cancelled=lambda: False):
    """progress(durum, yapılan, toplam). Hugging Face aracıyla indirir, olmazsa doğrudan indirir."""
    m, dest = CATALOG[key], model_path(key)
    if model_ready(key):
        return dest
    MODELS.mkdir(exist_ok=True)
    if not (dest.exists() and dest.stat().st_size == m["size"]):
        free = shutil.disk_usage(MODELS).free
        need = m["size"] - partial_size(key) + 2**30
        if free < need:
            raise UserError(t("e_space", a=gb(need), b=gb(free)))
        hf = hf_command()
        env = {**os.environ, "HF_HUB_DISABLE_TELEMETRY": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "1",
               "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1", "PYTHONIOENCODING": "utf-8"}
        partial = MODELS / ".cache" / "huggingface" / "download"
        for i in range(4 if hf else 0):
            if i > 1:
                env["HF_HUB_DISABLE_XET"] = "1"  # bazı ağlar Xet sunucusunu engelliyor
            p = subprocess.Popen([hf, "download", m["repo"], m["file"], "--revision", m["rev"], "--local-dir", str(MODELS)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, creationflags=NO_WINDOW)
            bind_to_us(p)
            seen, since = -1, time.monotonic()
            while p.poll() is None:
                if cancelled():
                    kill_tree(p)
                    raise UserError(t("e_cancel"))
                done = 0
                for f in partial.glob(f"*{m['sha']}*.incomplete"):
                    try:
                        done = max(done, f.stat().st_size)
                    except OSError:
                        pass
                progress(t("n_downloading"), min(done, m["size"]), m["size"])
                if done != seen:
                    seen, since = done, time.monotonic()
                elif time.monotonic() - since > 300:  # donmuş bağlantı: öldür, sıradaki deneme sürdürür
                    kill_tree(p)
                time.sleep(0.5)
            if p.returncode == 0 and dest.exists():
                break
            time.sleep(3)
        else:
            for f in partial.glob(f"*{m['sha']}*.incomplete"):  # iki yarım dosya diski doldurmasın
                f.unlink(missing_ok=True)
            download(f"https://huggingface.co/{m['repo']}/resolve/{m['rev']}/{m['file']}", dest,
                     progress=lambda a, b: progress(t("n_downloading"), a, m["size"]))
    if sha256_file(dest, lambda a, b: progress(t("n_verifying"), a, b)) != m["sha"]:
        dest.unlink()
        raise UserError(t("e_badfile"))
    dest.with_suffix(".ok").write_text(m["sha"])
    return dest


# --- süreçler ----------------------------------------------------------------

def kill_tree(proc):
    if proc.poll() is None:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, creationflags=NO_WINDOW)
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            pass


_job = None


def bind_to_us(proc):
    """Biz çökersek alt süreç de kapansın; yoksa model bellekte asılı kalır."""
    global _job
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    if _job is None:
        _job = k.CreateJobObjectW(None, None)
        info = (ctypes.c_byte * 144)()  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (x64)
        ctypes.c_uint32.from_buffer(info, 16).value = 0x2000  # KILL_ON_JOB_CLOSE
        k.SetInformationJobObject(_job, 9, info, 144)
    k.AssignProcessToJobObject(_job, int(proc._handle))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def gpu():
    """(aygıt, ad, MiB) ya da None. Birden çok kart varsa belleği en büyük olan."""
    if CPU_ONLY.exists():
        return None
    try:
        p = subprocess.run([str(LLAMA_DIR / "llama-server.exe"), "--list-devices"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", cwd=LLAMA_DIR, creationflags=NO_WINDOW, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.findall(r"(Vulkan\d+):\s*(.+?)\s*\((\d+) MiB", p.stdout + p.stderr)
    return max(((d, name, int(mb)) for d, name, mb in found), key=lambda x: x[2]) if found and p.returncode == 0 else None


def has_gpu():
    g = gpu()
    return g and g[1]


class Engine:
    """llama-server'ı açar, kapatır, akışlı yanıt okur."""
    CTX = 32768

    def __init__(self):
        self.proc = None
        self.current = None
        self.lock = threading.Lock()
        self.key = secrets.token_hex(16)
        self.port = 0
        self.idle = 10  # dakika; bu kadar boş kalınca bellek geri verilir, 0 ise hiç

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, model, lora=None):
        with self.lock:
            if self.alive() and self.current == (model, lora, self.idle):
                return
            self._stop()
            if not Path(model).exists():
                raise UserError(t("e_nofile"))
            # Ekran kartında dio: mmap dosyayı RAM'de de tutuyordu. Katman tablosu da karta giderse RAM 2,7 GB'tan 0,8 GB'a iniyor,
            # hız aynı kalıyor (ölçüldü); bunun için kartta yaklaşık 7 GB gerekiyor.
            # Sıradaki denemeler: önce tablo RAM'de, ekran kartı yoksa ya da sürücüsü sorunluysa işlemci.
            card, tries = gpu(), [["--device", "none"]]
            if card:
                tries.insert(0, ["-lm", "dio"])
                if card[2] >= 7900:
                    tries.insert(0, ["-lm", "dio", "-ot", f"per_layer_token_embd={card[0]}"])
            for extra in tries:
                if self._launch(model, lora, extra):
                    self.current = (model, lora, self.idle)
                    return
            raise UserError(t("e_start"))

    def _launch(self, model, lora, extra):
        self.port = free_port()
        DATA.mkdir(exist_ok=True)
        # -cram 0: llama-server varsayılan olarak 8 GB'a kadar RAM önbelleği tutar.
        cmd = [str(LLAMA_DIR / "llama-server.exe"), "-m", str(model), "--host", "127.0.0.1", "--port", str(self.port),
               "-c", str(self.CTX), "-fa", "on", "-np", "2", "-kvu", "--jinja",
               "--mmproj", str(model_path("vision")), "-cram", "0",
               "--no-ui", *(["--sleep-idle-seconds", str(self.idle * 60)] if self.idle else []), *extra]
        if lora:
            cmd += ["--lora", str(lora)]
        with open(DATA / "engine.log", "wb") as log:
            self.proc = subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=LLAMA_DIR,
                                         env={**os.environ, "LLAMA_API_KEY": self.key}, creationflags=NO_WINDOW)
        bind_to_us(self.proc)
        deadline = time.monotonic() + 420
        while time.monotonic() < deadline and self.proc.poll() is None:
            try:
                with local_open(f"http://127.0.0.1:{self.port}/health", timeout=3) as r:
                    if r.status == 200:
                        return True
            except OSError:
                time.sleep(0.4)
        self._stop()
        return False

    def _stop(self):
        if self.proc:
            kill_tree(self.proc)
        self.proc = self.current = None

    def stop(self):
        with self.lock:
            self._stop()

    def _lines(self, body, stop_flag):
        """Yanıtın satırları. Okuma ayrı iş parçacığında: model uzun istemi okurken de Durdur hemen çalışsın, bağlantı kopunca model de bırakır."""
        conn, got = http.client.HTTPConnection("127.0.0.1", self.port, timeout=900), queue.Queue()
        conn.connect()
        sock = conn.sock  # yanıt "Connection: close" ise conn.sock boşalıyor

        def read():
            try:
                conn.request("POST", "/v1/chat/completions", body, {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
                r = conn.getresponse()
                if r.status != 200:
                    got.put(UserError(t("e_model", x=r.read().decode("utf-8", "replace")[:300])))
                for line in r:
                    got.put(line)
                got.put(None)
            except Exception as e:  # okuyan taraf söyler
                got.put(e)
        threading.Thread(target=read, daemon=True).start()
        try:
            while not (stop_flag and stop_flag.is_set()):
                try:
                    x = got.get(timeout=.1)
                except queue.Empty:
                    continue
                if x is None:
                    return
                if isinstance(x, Exception):
                    raise x
                yield x
        finally:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def chat(self, messages, stop_flag=None, max_tokens=12000, **extra):
        """Metin parçalarını, en sonda da {"calls": [...], "finish": ...} sözlüğünü verir. Araç yazılırken None verir."""
        body = json.dumps({"messages": messages, "stream": True, "max_tokens": max_tokens, "temperature": 0.3, "top_p": 0.95,
                           "chat_template_kwargs": {"enable_thinking": False}, "id_slot": 0, **extra}).encode()
        calls, finish = {}, ""
        try:
            for line in self._lines(body, stop_flag):
                if not line.startswith(b"data: ") or line.strip() == b"data: [DONE]":
                    continue
                d = json.loads(line[6:])
                if "error" in d:
                    raise UserError(t("e_model", x=d["error"].get("message", d["error"])))
                if not d.get("choices"):
                    continue
                finish = d["choices"][0].get("finish_reason") or finish
                delta = d["choices"][0].get("delta", {})
                for c in delta.get("tool_calls") or []:
                    have = calls.setdefault(c.get("index", 0), {"name": "", "arguments": ""})
                    for k in have:
                        have[k] += (c.get("function") or {}).get(k) or ""
                    yield None
                if delta.get("reasoning_content"):  # düşünüyor: gösterilmez, yalnızca sürdüğü bildirilir
                    yield None
                if delta.get("content"):
                    yield delta["content"]
        except (OSError, http.client.HTTPException) as e:
            raise UserError(t("e_lost")) from e
        if stop_flag and stop_flag.is_set():
            return
        yield {"calls": [calls[i] for i in sorted(calls)], "finish": finish}


# --- yerel web sunucusu --------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    """Yalnızca bizim penceremize yanıt verir: Host denetimi, çerez anahtarı ve özel başlık."""
    page = "chat.html"
    get_routes, post_routes = {}, {}
    big = {}  # {yol: izin verilen en büyük gövde}

    def log_message(self, *a):
        pass

    def send(self, code, body=b"", ctype="application/json", extra=()):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; "
                         "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _cookie(self):
        return f"ea{self.server.server_port}"

    def _trusted(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            return False
        got = re.search(rf"\b{self._cookie()}=([0-9a-f]+)", self.headers.get("Cookie", ""))
        return bool(got) and secrets.compare_digest(got[1], self.server.token)

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}" and query == f"k={self.server.token}":
            return self.send(302, b"", "text/plain", [
                ("Location", "/"), ("Set-Cookie", f"{self._cookie()}={self.server.token}; HttpOnly; SameSite=Strict; Path=/")])
        if not self._trusted():
            return self.send(403, {"error": "Erişim yok."})
        if path in self.get_routes:
            return self._run(self.get_routes[path], query)
        name = self.page if path == "/" else path[1:]
        if name not in PAGES:
            return self.send(404, {"error": "Bulunamadı."})
        kind = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".ico": "image/x-icon"}.get(Path(name).suffix, "text/plain")
        self.send(200, PAGES[name], kind)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 <= n <= self.big.get(self.path, 4 << 20):
            return self.send(413, {"error": "Mesaj çok büyük."})
        raw = self.rfile.read(n)  # reddederken de oku: okunmamış gövde Windows'ta bağlantıyı koparıyor
        if not self._trusted() or self.headers.get("X-EA") != "1":
            return self.send(403, {"error": "Erişim yok."})
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            return self.send(400, {"error": "Geçersiz istek."})
        fn = self.post_routes.get(self.path)
        if not fn:
            return self.send(404, {"error": "Bulunamadı."})
        self._run(fn, body)

    def _run(self, fn, arg):
        try:
            out = fn(self, arg)
            if out is not None:
                self.send(200, out, "image/jpeg" if isinstance(out, bytes) else "application/json")
        except UserError as e:
            self.send(400, {"error": str(e)})
        except (ConnectionError, TimeoutError):
            pass
        except Exception as e:  # beklenmeyen hata pencereyi değil yalnızca isteği düşürsün
            log_error(e)
            try:
                self.send(500, {"error": explain(e)})
            except OSError:
                pass


def log_error(e):
    import traceback
    DATA.mkdir(exist_ok=True)
    with open(DATA / "errors.log", "a", encoding="utf-8") as f:
        f.write(time.strftime("%F %T ") + "".join(traceback.format_exception(e)) + "\n")


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # Windows'ta True iken başka program aynı kapıyı paylaşabiliyor


def serve(handler, port=0):
    """port: hep aynı kapı, tarayıcı mikrofon iznini adrese göre hatırlar. Doluysa rastgele biri."""
    try:
        srv = Server(("127.0.0.1", port), handler)
    except OSError:
        srv = Server(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    srv.token = secrets.token_hex(24)
    srv.url = f"http://127.0.0.1:{srv.server_port}/?k={srv.token}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def real_pixels():
    """Ekran ölçeği %100 değilken de Windows bize gerçek piksel versin: pencere yerleştirme ve renk okuma kaymasın."""
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError:
        pass


def fit(wide, high, area, scale):
    """Pencere boyutu ekrana sığsın: 1366x768'de ya da %150 ölçekte 800 piksel yükseklik görev çubuğunun altına taşar."""
    return max(480, min(wide, int(area[0] / scale) - 24)), max(400, min(high, int(area[1] / scale) - 24))


def open_window(url, wide=1180, high=800):
    """Tarayıcı çubuğu olmayan hafif pencere. Edge/Chrome yoksa varsayılan tarayıcı."""
    if os.environ.get("EA_NO_WINDOW"):
        print(url, flush=True)
        return
    r = (ctypes.c_long * 4)()
    ctypes.windll.user32.SystemParametersInfoW(0x30, 0, r, 0)  # görev çubuğu dışındaki alan
    size = "{},{}".format(*fit(wide, high, (r[2] - r[0], r[3] - r[1]), ctypes.windll.user32.GetDpiForSystem() / 96)) if r[2] > r[0] else f"{wide},{high}"
    bases = [os.environ.get(v) for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for base in filter(None, bases):
            exe = Path(base) / rel
            if exe.exists():
                p = subprocess.Popen([str(exe), f"--app={url}", f"--window-size={size}", f"--user-data-dir={DATA / 'window'}",
                                  "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                                  "--disable-background-networking", "--disable-sync"])
                time.sleep(1.5)
                if p.poll() in (None, 0):  # 0: açık tarayıcıya devretti
                    return
    if not webbrowser.open(url):
        message_box(t("e_browser"))


class Presence:
    """Pencere kapanınca programı kapatır. Sayfa düzenli ping atar, kapanırken bye der."""

    def __init__(self):
        self.last = time.monotonic() + 60
        self.limit = 150  # gizli pencerede tarayıcı zamanlayıcıyı dakikada bire düşürür

    def ping(self, *_):
        self.last, self.limit = time.monotonic(), 150
        return {}

    def bye(self, *_):
        self.last, self.limit = time.monotonic(), 6
        return {}

    def wait(self):
        tick = time.monotonic()
        while time.monotonic() - self.last < self.limit:
            time.sleep(1)
            if time.monotonic() - tick > 30:  # bilgisayar uykudan döndü
                self.last = time.monotonic()
            tick = time.monotonic()


def single_instance(name):
    """Aynı anda iki kurulum aynı dosyaya yazmasın. Kapanmakta olanı 10 saniye bekler."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    for _ in range(10):
        h = k.CreateMutexW(None, False, name)
        if ctypes.get_last_error() != 183:
            return True  # süreç bitene dek açık kalır
        k.CloseHandle(h)
        time.sleep(1)
    return False


def message_box(text):
    ctypes.windll.user32.MessageBoxW(None, text, "Evil Agent", 0x40)
