"""Hazır komutlar: "spotify aç", "sesi kıs", "youtube'da kedi ara" gibi istekler modele ve DeskDive'a gitmeden anında yapılır.

Programlar bu bilgisayarın kendi listesinden bulunur. Emin olunmayan her ileti modele bırakılır.
"""
import ctypes
import os
import re
import subprocess
import threading
import time
import urllib.parse
from pathlib import Path

import extras
import guides
from common import NO_WINDOW

RISKY = r"\.(exe|bat|cmd|ps1|vbs|js|msi|scr|lnk|reg|hta|com)$"
# Windows'un kendi programları: adı Windows'un diline göre değişir, kullanıcı başka dilde söyleyebilir
BUILTIN = {
    "calc": "hesap makinesi|calculator|rechner|taschenrechner|calculatrice|calculadora|calcolatrice|калькулятор|计算器|電卓",
    "notepad": "not defteri|notepad|editor|bloc notes|bloc de notas|blocco note|bloco de notas|блокнот|记事本|メモ帳",
    "mspaint": "paint|画图|ペイント",
    "explorer": "dosya gezgini|file explorer|explorer|datei explorer|explorateur de fichiers|explorador de archivos|esplora file|explorador de arquivos|проводник|文件资源管理器|エクスプローラー",
    "taskmgr": "görev yöneticisi|task manager|gestionnaire des tâches|administrador de tareas|gestione attività|gerenciador de tarefas|диспетчер задач|任务管理器|タスクマネージャー",
    "control": "denetim masası|control panel|systemsteuerung|panneau de configuration|panel de control|pannello di controllo|painel de controle|панель управления|控制面板|コントロールパネル",
    "cmd": "cmd|komut istemi|command prompt|eingabeaufforderung|invite de commandes",
    "ms-settings:": "ayarlar|windows ayarları|settings|einstellungen|paramètres|configuración|impostazioni|configurações|параметры|настройки|设置|設定",
    "microsoft.windows.camera:": "kamera|camera|caméra|cámara|fotocamera|câmera|камера|相机|カメラ",
    "ms-windows-store:": "microsoft store|mağaza",
    "devmgmt.msc": "aygıt yöneticisi|device manager", "diskmgmt.msc": "disk yönetimi|disk management", "services.msc": "hizmetler|services",
    "snippingtool": "ekran alıntısı aracı|snipping tool", "osk": "ekran klavyesi|on screen keyboard", "magnify": "büyüteç|magnifier",
    "shell:Downloads": "indirilenler|indirilenler klasörü|downloads|downloads folder", "shell:Personal": "belgeler|belgelerim|belgeler klasörü|documents|documents folder",
    "shell:My Pictures": "resimler|resimlerim|resimler klasörü|pictures|pictures folder", "shell:My Music": "müzik klasörü|müziklerim|music folder",
    "shell:My Video": "videolar|videolarım|videolar klasörü|videos|videos folder", "shell:Desktop": "masaüstü klasörü|desktop folder",
    "shell:RecycleBinFolder": "geri dönüşüm kutusu|çöp kutusu|recycle bin", "shell:MyComputerFolder": "bu bilgisayar|bilgisayarım|this pc|my computer",
    "ms-settings:network-wifi": "wifi|wi fi|wifi ayarları|kablosuz ağ|wifi settings", "ms-settings:network-status": "internet ayarları|ağ ayarları|network settings",
    "ms-settings:bluetooth": "bluetooth|bluetooth ayarları|bluetooth settings", "ms-settings:sound": "ses ayarları|sound settings", "ms-settings:display": "ekran ayarları|görüntü ayarları|display settings",
    "ms-settings:windowsupdate": "windows update|windows güncelleme|güncellemeler|güncelleme ayarları", "ms-settings:appsfeatures": "uygulamalar ve özellikler|program ekle kaldır|yüklü uygulamalar|installed apps|apps and features",
    "ms-settings:storagesense": "depolama|depolama ayarları|storage settings", "ms-settings:powersleep": "güç ayarları|uyku ayarları|power settings", "ms-settings:nightlight": "gece ışığı|gece ışığı ayarları|night light",
    "ms-settings:personalization-background": "duvar kağıdı ayarları|arka plan ayarları|wallpaper settings", "ms-settings:mousetouchpad": "fare ayarları|mouse settings", "ms-settings:printers": "yazıcılar|yazıcı ayarları|printers",
    "ms-settings:privacy-microphone": "mikrofon ayarları|microphone settings", "ms-settings:dateandtime": "tarih ve saat ayarları|saat ayarları|date and time settings", "ms-settings:defaultapps": "varsayılan uygulamalar|default apps",
    "ms-settings:startupapps": "başlangıç uygulamaları|startup apps",
    "https://www.youtube.com": "youtube", "https://www.google.com": "google", "https://www.instagram.com": "instagram", "https://web.whatsapp.com": "whatsapp|whatsapp web",
    "https://x.com": "twitter|x", "https://www.facebook.com": "facebook", "https://www.tiktok.com": "tiktok", "https://www.netflix.com": "netflix",
    "https://mail.google.com": "gmail", "https://github.com": "github", "https://www.twitch.tv": "twitch", "https://www.reddit.com": "reddit",
    "https://chatgpt.com": "chatgpt|chat gpt", "https://claude.ai": "claude ai", "https://gemini.google.com": "gemini", "https://huggingface.co": "hugging face|huggingface",
    "https://www.wikipedia.org": "wikipedia|vikipedi", "https://maps.google.com": "google maps|google haritalar|haritalar", "https://translate.google.com": "google translate|google çeviri|çeviri",
    "https://drive.google.com": "google drive", "https://www.linkedin.com": "linkedin", "https://www.pinterest.com": "pinterest", "https://web.telegram.org": "telegram web",
    "https://outlook.live.com": "outlook web|hotmail", "https://stackoverflow.com": "stack overflow|stackoverflow", "https://www.amazon.com.tr": "amazon", "https://www.trendyol.com": "trendyol",
    "https://www.hepsiburada.com": "hepsiburada", "https://www.sahibinden.com": "sahibinden", "https://eksisozluk.com": "ekşi sözlük|ekşi", "https://www.turkiye.gov.tr": "e devlet|edevlet",
    "https://store.steampowered.com": "steam mağazası|steam store", "https://www.bing.com": "bing", "https://yandex.com": "yandex",
}
ALIAS = {"chrom": "chrome", "krom": "chrome", "insta": "instagram", "yt": "youtube", "vscode": "visual studio code", "vs code": "visual studio code", "wp": "whatsapp", "dc": "discord", "ps": "photoshop", "epic": "epic games launcher"}
# Tek başına bir programı değil, bir işi anlatan sözcükler
VAGUE = {"dosya", "dosyayi", "klasor", "klasoru", "oyun", "program", "uygulama", "sayfa", "site", "pencere", "sekme", "muzik", "video", "resim", "isik", "ses", "bir sey",
         "file", "folder", "game", "app", "window", "tab", "page", "website", "music", "picture", "it", "this", "that", "bunu", "sunu", "onu"}
BEFORE = r"(?:(?:hadi|hemen|lütfen|lutfen|bana|benim|şu|su|bi|bir|please|now|can you|could you|bitte|por favor|per favore|s'il te plaît|s'il vous plaît|пожалуйста|请|" \
         r"(?:masaüstü|masaustu|bilgisayar|pc)\w*(?:nde|nda|mde|mda|de|da|den|dan)(?:ki)?|from (?:the |my )?desktop)[\s,]+)*"
ASKS = [re.compile(rf"^{BEFORE}(?P<n>.+?)\s+(?:uygulamasını |programını |oyununu |uygulamasini |programini )?"
                   r"(?:aç|ac|açar mısın|acar misin|açarmısın|acarmisin|açsana|acsana|açabilir misin|başlat|baslat|çalıştır|calistir|öffnen|starten|(?:を)?開いて|(?:を)?起動して)(?:\s+(?:lütfen|lutfen|hemen|bana|artık|bitte))*[\s.!?]*$", re.I),
        re.compile(rf"^{BEFORE}(?:open|launch|start|run|öffne|starte|ouvre|ouvrez|lance|lancez|abre|abra|abrir|inicia|inicie|apri|avvia|открой|запусти|打开|启动|開啟)\s*(?:the |my |den |die |das |le |la |les |el |los |il |lo |o |a )?"
                   r"(?P<n>.+?)(?:\s+(?:app|application|program|for me|from (?:the |my )?desktop|please|bitte|por favor|per favore|пожалуйста))*[\s.!?。]*$", re.I),
        re.compile(r"^(?P<n>.+?)を(?:開いて|起動して|開く|起動)(?:ください)?[。!]*$")]

# Tuş kodları: ses 173-175, medya 176-179. Kalıplar flat() edilmiş metinle eşleşir.
DO = [
    (r"(?:bana )?(?:su anki )?saati (?:de )?(?:soyle|yaz|goster)|(?:tell|show) me the time", "time"), (r"(?:bana )?(?:bugunun )?tarihi (?:de )?(?:soyle|yaz|goster)|(?:tell|show) me the date", "date"),(r"(?:sesi|sesini|ses|volume|set (?:the )?volume(?: to)?) (?:yuzde |to )?(?P<n>\d{1,3})(?: ?(?:e|a|ye|ya|i|u|percent))?(?: (?:yap|ayarla|getir|cikar|dusur|indir))?", "volume"),
      (r"sesi (?:kapat|kes)|sessize al|(?:pcyi |bilgisayari )?sustur|mute(?: (?:the )?(?:sound|volume|pc))?", "mute"),
      (r"sesi (?:biraz )?(?:daha )?(?:ac|arttir|artir|yukselt)|volume up|turn (?:it|the volume|the sound) up|unmute", "louder"),
      (r"sesi (?:biraz )?(?:daha )?(?:kis|azalt|dusur)|volume down|turn (?:it|the volume|the sound) down", "quieter"),
      (r"(?:sarkiyi|muzigi|videoyu|calani) (?:durdur|duraklat|devam ettir|baslat|oynat)|(?:pause|resume|play)(?: (?:the )?(?:music|song|video))?", "pause"),
      (r"(?:sonraki|siradaki) sarki(?:ya gec|yi ac|yi cal)?|sarkiyi (?:gec|degistir|atla)|next (?:song|track)|skip(?: (?:this )?(?:song|track))?", "next"),
      (r"onceki sarki(?:ya don|ya gec|yi ac|yi cal)?|previous (?:song|track)", "previous"),
      (r"(?:bilgisayari|pcyi|pc yi|ekrani) kilitle|lock (?:the |my )?(?:pc|computer|screen)", "lock"),
      (r"masaustu(?:ne|nu) (?:gec|gel|git|goster|don|ac)|(?:tum|butun) pencereleri (?:kucult|indir)|(?:show|go to) (?:the |my )?desktop|minimize all(?: windows)?", "desktop"),
      (r"pencereleri (?:geri getir|geri ac)|restore (?:the |my |all )?windows", "restore"),
      (r"(?:ekran goruntusu|ekran resmi|ss|screenshot) al|(?:take a )?screenshot", "snip"),
      (r"saat kac(?: oldu)?|what time is it|what s the time", "time"),
      (r"bugun (?:gunlerden ne|ayin kaci|tarih ne|hangi gun)|(?:bugunun )?tarihi? ne(?:dir)?|what (?:day|date) is it(?: today)?|what s the date(?: today)?", "date")]
WEB = {"google": "https://www.google.com/search?q=", "youtube": "https://www.youtube.com/results?search_query=", "wikipedia": "https://www.wikipedia.org/w/index.php?search=",
       "harita": "https://www.google.com/maps/search/", "trendyol": "https://www.trendyol.com/sr?q=", "hepsiburada": "https://www.hepsiburada.com/ara?q=", "amazon": "https://www.amazon.com.tr/s?k=",
       "n11": "https://www.n11.com/arama?q=", "github": "https://github.com/search?q=", "reddit": "https://www.reddit.com/search/?q=", "pinterest": "https://tr.pinterest.com/search/pins/?q=", "bing": "https://www.bing.com/search?q="}
_SITE = r"(?P<s>google|youtube|wikipedia|vikipedi|internet|harita|web|trendyol|hepsiburada|amazon|n11|github|reddit|pinterest|bing)"
SEARCH = [re.compile(rf"^{_SITE}\w*(?:['’ ]?(?:da|de|ta|te|dan|den))?\s+(?P<q>.+?)(?:['’][yn]?[ıiuü])?\s+(?:ara|arat|bul|aratır mısın|arar mısın|araştır|göster)[\s.!?]*$", re.I),
          re.compile(r"^(?P<s>youtube)\w*(?:['’ ]?(?:da|de|dan|den))?\s+(?P<q>.+?)\s+(?:aç|ac)[\s.!?]*$", re.I),
          re.compile(r"^search\s+(?:for\s+)?(?P<q>.+?)\s+(?:on|in)\s+(?P<s>google|youtube|wikipedia|amazon|github|reddit|pinterest|bing)[\s.!?]*$", re.I),
          re.compile(r"^search\s+(?P<s>google|youtube|wikipedia)\s+for\s+(?P<q>.+?)[\s.!?]*$", re.I)]
# "kedi videosu ara, ilkini aç": arama işin yalnızca yarısı, gerisi ekranda yapılır
MORE = re.compile(r"\b(?:ara|arat|aratıp|arayıp|ilk|ilki|ilkini|first|search|open)\b|['’][ıiuün]*n son\b", re.I)
ADDRESS = re.compile(r"^(?:open |go to )?(?P<u>(?:https?://)?(?:[a-z0-9-]+\.)+(?:com|net|org|io|dev|app|gov|edu|tv|me|co|tr|de|fr|es|it|br|ru|cn|jp|uk|eu|info|ai)(?:\.[a-z]{2})?(?:/\S*)?)(?:['’]?\s*[yn]?[ıiuü])?(?:\s+(?:sitesini\s+|adresini\s+)?(?:aç|ac|gir|git))?[\s.!?]*$", re.I)
CLOSE = [re.compile(rf"^{BEFORE}(?P<n>.+?)\s+(?:uygulamasını |programını |penceresini )?(?:kapat|kapatır mısın|kapatsana|kapa)[\s.!?]*$", re.I), re.compile(r"^(?:please )?close (?:the |my )?(?P<n>.+?)(?: (?:app|window|please))*[\s.!?]*$", re.I)]
# Pencere başlığının sonu -> (kullanıcının dediği ad, program)
BROWSERS = {"Google Chrome": ("chrome", "chrome.exe"), "Microsoft Edge": ("edge", "msedge.exe"), "Mozilla Firefox": ("firefox", "firefox.exe"),
            "Brave": ("brave", "brave.exe"), "Opera": ("opera", "opera.exe"), "Vivaldi": ("vivaldi", "vivaldi.exe")}
_B = r"(?P<b>chrome|chromu?|krom|edge|firefox|brave|opera|vivaldi)"
INSIDE = [re.compile(rf"^{BEFORE}(?:google )?{_B}['’]?(?:\s?(?:da|de|dan|den|ta|te|un|in|üzerinden|üstünden|ile))\s+(?P<n>.+)$", re.I),
          re.compile(rf"^(?P<n>.+?)\s+(?:google )?{_B}['’]?\s?(?:da|de|dan|den|ta|te|ile)\s+(?:aç|ac)[\s.!?]*$", re.I),
          re.compile(rf"^(?P<n>(?:open|search|go to) .+?)\s+(?:in|on|with|using)\s+(?:google )?{_B}[\s.!?]*$", re.I)]
THEN = re.compile(r"\s*(?:,\s*)?\b(?:sonrasında|sonra|ardından|and then|then)\b\s*,?\s*", re.I)

_lock = threading.Lock()
preferred = lambda: ""  # agent.py Ayarlar'daki tarayıcıyı bağlar
_apps, _at = [], 0.0


def desktops():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            mine = Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
    except OSError:
        mine = Path.home() / "Desktop"
    return [mine, Path(os.environ.get("PUBLIC", "C:/Users/Public")) / "Desktop"]


def flat(s):
    s = s.lower().replace("i̇", "i")
    return re.sub(r"[^\w+#]+", " ", s.translate(str.maketrans("ıçğöşü", "icgosu"))).strip()


def apps(fresh=0):
    """[(ad, hedef)]: masaüstündekiler, sonra Başlat menüsü. fresh: en çok kaç saniyelik liste yeter, 0 yaş sormaz."""
    global _apps, _at
    with _lock:
        if _apps and not (fresh and time.monotonic() - _at > fresh):
            return _apps
        found = []
        for d in desktops():
            try:
                found += [(p.stem if p.suffix.lower() in (".lnk", ".url") else p.name, str(p)) for p in d.iterdir()]
            except OSError:
                pass
        try:
            p = subprocess.run(["powershell.exe", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | % { $_.Name + [char]9 + $_.AppID }"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW, timeout=30)
            found += [(n, "shell:AppsFolder\\" + i) for n, _, i in (x.partition("\t") for x in p.stdout.splitlines()) if i]
        except (OSError, subprocess.TimeoutExpired):
            pass
        _apps, _at = [f for f in found if not re.search(r"uninstall|kaldır|deinstall|désinstall|desinstal|disinstalla|удал", f[0], re.I)], time.monotonic()
        return _apps


def warm():
    threading.Thread(target=apps, args=(60,), daemon=True).start()


def bare(want):
    """Adın kendisi ve Türkçe ekleri atılmış halleri: spotifyi, discordu, not defterini."""
    forms = [want]
    for end in (r" ?[yn]?[iu]$", r" ?[iu]$"):
        x = re.sub(end, "", want)
        if len(x) > 1 and x not in forms:
            forms.append(x)
    return forms


def find(name, loose=True):
    """(ad, hedef) ya da None. loose: adın içinde geçmesi de yeter."""
    forms, found = [ALIAS.get(w, w) for w in bare(flat(name))], [(flat(n), n, target) for n, target in apps()]
    if not forms[0]:
        return None
    for w in forms:  # tam ad
        for f, n, target in found:
            if f == w:
                return n, target
    for w in forms:
        for target, names in BUILTIN.items():
            if w in map(flat, names.split("|")):
                return next(x for x in names.split("|") if flat(x) == w), target
    for w in forms:  # sözcük olarak geçiyor: chrome -> Google Chrome
        hits = [(n, target) for f, n, target in found if len(w) > 2 and f" {w} " in f" {f} "] or \
               [(n, target) for f, n, target in found if loose and len(w) > 2 and w in f]
        if hits:
            return min(hits, key=lambda h: len(h[0]))
    return None


def wanted(text):
    """İletideki hazır işler: [(ad, hedef)]. Tek parçası bile tanınmazsa boş: bütün işi model yapar."""
    text = " ".join(text.split())
    if text and len(text) <= 600 and (small := extras.match(text, flat)):
        return small
    if not text or len(text) > 160 or "deskdive" in text.lower():  # DeskDive istendiyse onu model sürer
        return []
    out = []
    for part in THEN.split(re.sub(r"^\s*(?:ilk (?:başta|basta|olarak|önce|once)|ilk|önce|once|first)\s+", "", text, flags=re.I)):
        hits = _one(part)
        if not hits:
            return []
        out += hits
    return out


def browsers():
    """Bu bilgisayarda kurulu tarayıcılar: {"chrome": tam yol}"""
    import winreg
    found = {}
    for name, exe in BROWSERS.values():
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                path = winreg.QueryValue(root, rf"Software\Microsoft\Windows\CurrentVersion\App Paths\{exe}").strip('"')
            except OSError:
                continue
            if os.path.isfile(path):
                found[name] = path
                break
    return found


def used_browser(name=""):
    """Sitenin açılacağı tarayıcının adı: istenen, Ayarlar'daki ya da Windows varsayılanı. Tanımadığımız bir tarayıcıysa boş."""
    import winreg
    if name or preferred():
        return name or preferred()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice") as k:
            kind = winreg.QueryValueEx(k, "ProgId")[0].lower()
    except OSError:
        return ""
    return next((n for n, _ in BROWSERS.values() if n in kind), "")


def site_of(name):
    """Bilinen sitenin adresi ya da boş."""
    forms = {ALIAS.get(w, w) for w in bare(flat(name))}
    return next((url for url, names in BUILTIN.items() if url.startswith("https:") and forms & set(map(flat, names.split("|")))), "")


def address(text, site="google"):
    """Adres çubuğuna yazılanın karşılığı: site adresi, bilinen site adı ya da arama."""
    text = " ".join(text.split())
    if m := ADDRESS.match(text):
        return m["u"] if m["u"].lower().startswith("http") else "https://" + m["u"]
    return site_of(text) or WEB[site] + urllib.parse.quote_plus(text)


def browse(url, name=""):
    """Adresi istenen, yoksa Ayarlar'da seçilen, o da yoksa varsayılan tarayıcıda açar. Kabuk komutu kurulmaz: adres tek parametredir."""
    if not re.match(r"https?://[^\s\"]+$", url, re.I):
        raise ValueError("not a web address")
    path = browsers().get(name or preferred())
    os.startfile(path, "open", f'"{url}"') if path else os.startfile(url)


def _one(text):
    plain = re.sub(r"^(?:lutfen|hadi|hemen|bana|please) | (?:lutfen|please|hemen|misin|musun)$", "", flat(text))
    for pattern, what in DO:
        if m := re.fullmatch(pattern, plain):
            return [(text, f"do:{what}:{m.groupdict().get('n') or ''}")]
    for p in INSIDE:
        if m := p.match(text):
            name = "chrome" if m["b"].lower() in ("chrom", "chromu", "krom") else m["b"].lower()
            inner = m["n"] if re.match(r"(?:open|search|go to) ", m["n"], re.I) or p is INSIDE[0] else m["n"] + " aç"
            inner = re.sub(r"^(?:yeni sekmede|yeni sekme aç(?:ıp)?)\s+", "", inner)
            known = next((site_of(a["n"]) for a in (ask.match(inner) for ask in ASKS) if a), "")  # Instagram program olarak da kurulu olabilir, tarayıcıda site istendi
            hits = [(known.split("/")[2].removeprefix("www."), known)] if known else _one(inner) or [(q["q"], address(q["q"])) for q in [re.match(r"(?P<q>.+?)\s+(?:ara|arat|araştır)[\s.!?]*$", inner, re.I)] if q]
            return [(n, f"in:{name}:{h}") for n, h in hits] if hits and all(h.startswith("http") for _, h in hits) and name in browsers() else []
    for p in SEARCH:
        if (m := p.match(text)) and not MORE.search(m["q"]):
            site = {"vikipedi": "wikipedia", "internet": "google", "web": "google"}.get(m["s"].lower(), m["s"].lower())
            return [(f"{site}: {m['q']}", WEB[site] + urllib.parse.quote_plus(m["q"]))]
    if m := ADDRESS.match(text):
        return [(m["u"], m["u"] if m["u"].lower().startswith("http") else "https://" + m["u"])]
    for p in CLOSE:
        if (m := p.match(text)) and flat(m["n"]) not in VAGUE and windows_of(m["n"]):
            return [(text, "close:" + m["n"])]
    for ask in ASKS:
        m = ask.match(text)
        if not m:
            continue
        out = []
        for part in re.split(r"\s*(?:,|\+(?=\s)|\s(?:ve|ile|and|und|et|y|e|и)\s|和|と)\s*", m["n"]):
            hit = None if not flat(part) or flat(part) in VAGUE else find(part, loose=False)
            if not hit or is_program_file(hit[1]):
                break
            out.append(hit)
        else:
            return out
    return []


def windows_of(name):
    """Bu programın açık pencereleri: süreç adı ya da pencere başlığının son parçası tutmalı."""
    u, k, found = ctypes.windll.user32, ctypes.windll.kernel32, []
    forms = {ALIAS.get(w, w) for w in bare(flat(name))}
    forms |= {flat(x) for names in BUILTIN.values() for x in names.split("|") if forms & set(map(flat, names.split("|")))}
    stems = [g[1] for k_, g in guides.GUIDES.items() if g[1] and k_ != "browser" and guides.PATTERN[k_].fullmatch(name.strip())]  # OBS'in süreci obs64
    k.OpenProcess.restype = ctypes.c_void_p

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def each(hwnd, _):
        h, title, exe, pid, n = ctypes.c_void_p(hwnd), ctypes.create_unicode_buffer(300), ctypes.create_unicode_buffer(520), ctypes.c_uint(), ctypes.c_uint(520)
        u.GetWindowTextW(h, title, 300)
        if not title.value or title.value in ("Evil Agent", "Program Manager") or not u.IsWindowVisible(h):
            return True
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        p = ctypes.c_void_p(k.OpenProcess(0x1000, False, pid.value))
        if p.value:
            k.QueryFullProcessImageNameW(p, 0, exe, ctypes.byref(n))
            k.CloseHandle(p)
        stem = flat(Path(exe.value).stem)
        last = flat(re.split(r" [-–—] ", title.value)[-1])
        if {stem, last} & forms or any(re.fullmatch(x, Path(exe.value).stem, re.I) for x in stems) or any(len(w) > 3 and last.endswith(" " + w) for w in forms):
            found.append(hwnd)
        return True
    u.EnumWindows(each, None)
    return found


def owns(name, title):
    """Bu başlıktaki pencere o programın mı? Sayfa başlığı değişebildiği için son parça (program adı) da yeter; aynı sürecin iletişim kutuları da sayılır."""
    u, last = ctypes.windll.user32, lambda x: flat(re.split(r" [-–—] ", x)[-1])

    def pid(h):
        n = ctypes.c_uint()
        u.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(n))
        return n.value
    mine = windows_of(name)
    for h in mine:
        b = ctypes.create_unicode_buffer(300)
        u.GetWindowTextW(ctypes.c_void_p(h), b, 300)
        if last(b.value) == last(title):
            return True
    u.FindWindowW.restype = ctypes.c_void_p
    h = u.FindWindowW(None, title)
    return bool(h) and pid(h) in map(pid, mine)


def to_front(name, wait=3):
    """Az önce açılan programın penceresini öne getirir. Öndeyse True; gelmediyse False, o zaman tıklamak başka programa gider."""
    u, k, end = ctypes.windll.user32, ctypes.windll.kernel32, time.monotonic() + wait
    u.GetForegroundWindow.restype = ctypes.c_void_p
    while time.monotonic() < end:
        found, now = windows_of(name), u.GetForegroundWindow()
        if now in found:
            return True
        if found:
            h, me, other = ctypes.c_void_p(found[0]), k.GetCurrentThreadId(), u.GetWindowThreadProcessId(ctypes.c_void_p(now), None)
            u.AttachThreadInput(me, other, True)  # Windows yalnızca öndeki programın pencere değiştirmesine izin veriyor
            if u.IsIconic(h):
                u.ShowWindow(h, 9)
            u.BringWindowToTop(h)
            u.SetForegroundWindow(h)
            u.AttachThreadInput(me, other, False)
        time.sleep(0.25)
    return False


def run(target):
    """Hedefi açar ya da işi yapar. Söylenecek bir sonuç varsa metin ya da (metin anahtarı, değer) döner. Açılamazsa OSError."""
    if target.startswith("x:"):
        return extras.run(target)
    if target.startswith("close:"):
        for h in windows_of(target[6:]):
            ctypes.windll.user32.PostMessageW(ctypes.c_void_p(h), 0x10, 0, 0)  # WM_CLOSE: program kaydedilmemiş işi sorar
        return None
    if target.startswith(("http:", "https:", "in:")):
        name, url = target[3:].split(":", 1) if target.startswith("in:") else ("", target)
        browse(url, name)
        return None
    if target == "do:can":
        names = {a.lower() for a, x in apps() if re.search(r"^shell:|\.(?:lnk|exe|appref-ms)$", x, re.I) and not re.search(r"uninstall|kaldır|read ?me|\bhelp|yardım|kılavuz|manual|documentation|website|web site|\w\.\w{2,4}$", a, re.I)}
        return "a_can", str(len(names)), str(len(guides.GUIDES)), str(len(extras.kit.SKILLS) + len(DO) - 2)
    if not target.startswith("do:"):
        os.startfile(target)
        return None
    what, n = target[3:].split(":")
    u = ctypes.windll.user32

    def press(*keys):
        for key in keys:
            u.keybd_event(key, 0, 0, 0)
            u.keybd_event(key, 0, 2, 0)
    if what == "volume":  # her basış 2 puan: önce sıfıra in, sonra istenen yere çık
        press(*[174] * 50, *[175] * round(min(int(n), 100) / 2))
    elif what in ("desktop", "restore"):
        u.PostMessageW(ctypes.c_void_p(u.FindWindowW("Shell_TrayWnd", None)), 0x111, 419 if what == "desktop" else 416, 0)
        time.sleep(0.4)
    elif what == "lock":
        u.LockWorkStation()
    elif what == "snip":
        os.startfile("ms-screenclip:")
    elif what in ("time", "date"):
        return time.strftime("%H:%M" if what == "time" else "%d.%m.%Y")
    else:  # sessiz: önce ses tuşu sessizliği kaldırır, sonra kesin olarak kapanır
        press(*{"mute": [174, 175, 173], "louder": [175] * 5, "quieter": [174] * 5, "pause": [179], "next": [176], "previous": [177]}[what])
    return None


def is_program_file(target):
    """Kısayol olmayan çalıştırılabilir dosya: bunlar izin yolundan geçer."""
    return bool(re.search(RISKY, target, re.I)) and not target.startswith(("shell:", "https:", "http:", "in:")) and not target.lower().endswith(".lnk")
