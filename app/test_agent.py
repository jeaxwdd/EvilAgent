"""Model gerektirmeyen denetimler. Çalıştır: runtime\\env\\Scripts\\python.exe app\\test_agent.py"""
import base64
import re
import http.client
import json
import tempfile
import threading
import time
from pathlib import Path

import agent
import anger
import common
import desk
import extras
import kit
import kit_more
import launch
import memory
import tools

tools.DATA = Path(tempfile.mkdtemp())  # testler gerçek yedeklere karışmasın

stop = threading.Event()


def test_stray():
    m = agent.STRAY.search('Bakıyorum.\nlist_dir{path:<|"|>C:/x y<|"|>,offset:5}')
    assert m[1] == "list_dir" and json.loads(agent.stray_args(m[2])) == {"path": "C:/x y", "offset": 5}
    m = agent.STRAY.search('<|tool_call>call:write_file{path:<|"|>a.py<|"|>,content:<|"|>d = {1: "x"}\nprint(d)<|"|>}<tool_call|>')
    assert m[1] == "write_file" and json.loads(agent.stray_args(m[2]))["content"] == 'd = {1: "x"}\nprint(d)'
    for text in ("merhaba", "```js\nconst a = {b: 1}\n```", "fonksiyon f(x) {return x}"):
        m = agent.STRAY.search(text)
        assert not m or m[1] not in tools.NAMES, text


def test_language():
    agent.settings = lambda: {"reply": "", "note": "", "quick": True, "mode": "auto", "heretic": False}
    common.LANG = "en"
    for text, want in (("merhaba", "Turkish"), ("masaüstümde ne var", "Turkish"), ("hello, how are you", "English"), ("was ist ein Compiler", "German"),
                       ("hola, qué hay en mi escritorio", "Spanish"), ("ouvre le fichier et dis moi", "French"), ("привет", "Russian"), ("你好", "Simplified Chinese"),
                       ("画面を見て", "Japanese"), ("ciao, cosa c'è sul desktop", "Italian"), ("olá, o que há na pasta", "Portuguese"), ("asdf", "English")):
        assert agent.reply_language(text) == want, (text, agent.reply_language(text))
    common.LANG = "tr"
    assert agent.reply_language("asdf") == "Turkish"
    agent.settings = lambda: {"reply": "de", "note": "", "quick": True, "mode": "auto", "heretic": False}
    assert agent.reply_language("merhaba") == "German"


def test_place():
    b = {"x": 0, "y": 0, "width": 1000, "height": 500}
    found = {"items": [{"kind": "button", "name": "Kaydet", "window": "Form", "x": 500, "y": 250}, {"kind": "button", "name": "Dışarıda", "window": "Form", "x": 1500, "y": 10}],
             "words": [["Kaydet", 480, 245, 40, 10, "Form"], ["\n", 0, 0, 0, 0, ""], ["Stok", 100, 50, 30, 10, "Form"], ["kodu", 135, 50, 30, 10, "Form"],
                       ["Uzak", 600, 50, 30, 10, "Form"], ["\n", 0, 0, 0, 0, ""], ["Gizli", 10, 10, 30, 10, "Evil Agent"], ["\n", 0, 0, 0, 0, ""]]}
    items = desk.place(found, b, (1000, 500))
    assert [i[1] for i in items] == ["Kaydet", "Stok kodu", "Uzak"], items
    assert items[0][3:] == (.5, .5)
    d = desk.Desk()
    d.items = items
    assert d.target(1) == {"point": {"x": .5, "y": .5}}
    for bad in (0, 9, None, "x", (1, "Yok")):
        try:
            d.target(*(bad if isinstance(bad, tuple) else (bad,)))
        except ValueError:
            continue
        raise AssertionError(bad)
    assert d.find(3, "kaydet")[1] == "Kaydet" and d.find(2, "Stok kodu")[1] == "Stok kodu" and d.find(99, "uzak")[1] == "Uzak"
    assert not d.on_desktop()
    d.items = [("listitem", "Steam", "desktop", .1, .1), ("button", "Ara", "taskbar", .1, .9)]
    assert d.on_desktop()
    sent, was = [], (tools.screen, tools.launch.desktops, tools.launch.run)  # penceredeki "Oyun" yazısı değil masaüstündeki simge tıklanmalı
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "Oyun.lnk").touch()
        d.items = [("text", "Oyun", "Sohbet", .5, .5)]
        d.look = lambda: ("liste", None)
        d.act = lambda x: sent.append(x) or {"status": "executed"}
        try:
            tools.screen, tools.launch.desktops = d, lambda: [Path(t)]
            tools.launch.run = lambda x: setattr(d, "items", [("listitem", "Steam", "desktop", .1, .1), ("listitem", "Oyun", "desktop", .2, .3)])
            assert tools.run("click", {"number": 1, "name": "Oyun", "double": True}, stop)[0]
        finally:
            tools.screen, tools.launch.desktops, tools.launch.run = was
    assert sent == [{"click": {"target": {"point": {"x": .2, "y": .3}}, "button": "left", "count": 2}}], sent
    assert desk.chord("ctrl+S") == ["Ctrl", "s"] and desk.chord("alt+f4") == ["Alt", "F4"]


def test_browser():
    d, was, opened = desk.Desk(), (tools.screen, tools.launch.browse, tools.launch.browsers), []
    d.items = [("text field", "Adres ve arama çubuğu (empty)", "Yeni Sekme - Google Chrome", .3, .05), ("button", "Bir", "Hesap Makinesi", .1, .5), ("button", "Kapat", "A", .1, .1),
               ("button", "Kapat", "B", .2, .1), ("text", "Kaydet", "A", .3, .3), ("text field", "Ad: (empty)", "Form", .4, .4), ("combobox", "Ara (empty)", "YouTube - Google Chrome", .5, .1)]
    d.look = lambda: ("liste", None)
    d.act = lambda x: opened.append(x) or {"status": "executed"}
    try:
        tools.screen, tools.launch.browsers = d, lambda: {"chrome": "c.exe"}
        tools.launch.browse = lambda url, name="": opened.append((url, name))
        for n, text, want in ((1, "instagram.com", "https://instagram.com"), (1, "youtube", "https://www.youtube.com"), (1, "hava durumu", "https://www.google.com/search?q=hava+durumu"),
                              (7, "kedi", "https://www.youtube.com/results?search_query=kedi")):
            opened.clear()
            threading.Timer(.05, stop.set).start()  # 2 saniyelik beklemeyi kısaltır
            assert tools.run("type_text", {"text": text, "number": n}, stop)[0] and opened == [(want, "chrome")], opened
            stop.clear()
        opened.clear()
        assert tools.run("type_text", {"text": "Ali", "number": 6}, stop)[0] and [list(x) for x in opened] == [["click"], ["text"]]
        assert tools.run("open_path", {"target": "instagram", "browser": "Google Chrome"}, stop)[0] and opened[-1] == ("https://www.instagram.com", "chrome")
        assert not tools.run("open_path", {"target": "instagram", "browser": "opera"}, stop)[0]
        plan = lambda line: (agent.planned(line) or {}).get("args")
        assert plan("switch to Spotify") == {"target": "Spotify", "running": True} and plan("click one")["name"] == "Bir" and plan("click Bir") == {"name": "Bir", "number": 2} and plan("double click bir")["double"]
        assert plan("type Ali into Ad") == {"text": "Ali", "number": 6, "name": "Ad: (empty)"} and plan("open https://a.com in chrome") == {"target": "https://a.com", "browser": "chrome"}
        d.items += [("text field", "Ürün, kategori veya marka ara", "Mağaza - Google Chrome", .5, .2), ("button", "Search", "Mağaza - Google Chrome", .6, .2)]
        assert plan("click search button") is None  # o pencere önde değil
        d.items = [("text field", "Adres ve arama çubuğu", "Mağaza - Google Chrome", .3, .05), ("button", "Şarkı ara", "Mağaza - Google Chrome", .7, .05)] + d.items[-2:]
        assert plan("type a into search box")["number"] == 3 and plan("click search button")["number"] == 4
        d.items[2] = ("button", *d.items[2][1:])  # basınca açılan kutu
        assert plan("type a into search box")["number"] == 3
        d.items.append(("button", "Kapat", "Mağaza - Google Chrome", .9, .1))
        d.items.append(("button", "Kapat", "B", .9, .1))
        assert not tools.run("type_text", {"text": "a"}, stop)[0]  # hangi kutu belli değil
        assert plan("click Kapat") is None and plan("click Kaydet") is None and plan("read display") is None  # iki tane, yalnızca yazı, eylem değil
    finally:
        tools.screen, tools.launch.browse, tools.launch.browsers = was
    for bad in ('https://a.com" --x', "file:///c:/a", "calc.exe"):
        try:
            tools.launch.browse(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    assert desk.sums(["open hesap makinesi", "click 1", "click 2", "click Artı", "click 30", "click Eşittir", "read display"], "12 artı 30 yap") == ["open hesap makinesi", "type 12+30=", "read display"]
    assert desk.sums(["click Bir"], "düğmelere basarak yap") == ["click Bir"] and desk.sums(["click Kaydet"], "kaydet") == ["click Kaydet"]
    d.items = [("button", "Bir", "Hesap", .1, .1), ("text", "%30 kullanıldı", "Sohbet", .2, .2)]
    assert d.only("1") == d.only("one") == 1
    d.items += [("text", "Ad:", "Form", .1, .1), ("text field", "Ad (empty)", "Form", .2, .1)]
    assert d.find(4, "Ad")[0] == d.find(3, "Ad")[0] == "text field"
    try:
        raise AssertionError(d.find(2, "30"))  # "30" düğmesi yok, içinde 30 geçen yazıya tıklanmaz
    except ValueError:
        pass
    d.replies, d._send = __import__("queue").Queue(), lambda o: d.replies.put({"id": o["id"], "error": {"message": "Action rejected: session is currently paused."}})
    d.n = 0
    try:
        raise AssertionError(d._rpc("tools/call", {}))
    except desk.Paused:
        pass
    row = [("dataitem", "Şarkı", "Spotify", .5, .5), ("button", "Şarkı", "Spotify", .51, .5), ("button", "Şarkı", "Spotify", .5, .8)]
    assert desk.thin(row) == row[1:] and len(desk.thin([("button", str(n), w, .1, n / 99) for w in ("Ön", "Arka", "taskbar") for n in range(130)])) == 120 + 8 + 25
    assert desk.short("x" * 100 + " - Google Chrome").endswith("Google Chrome")


def test_scope_of():
    for args, want in (({"target": "Not Defteri"}, "Not Defteri"), ({"target": "https://a.com", "browser": "chrome"}, "chrome"), ({"target": "a.com", "browser": "edge"}, "edge"),
                       ({"target": "C:/x/Steam.lnk"}, "Steam"), ({"target": "C:/x/rapor.docx"}, ""), ({"target": "ms-settings:bluetooth"}, "settings")):
        assert agent.scope_of(args) == want, args


def test_search_step():
    go = lambda *x: agent.search_step(list(x))
    assert go("open https://www.hepsiburada.com in chrome", "type mouse pad into search box", "click search button") == ["open https://www.hepsiburada.com/ara?q=mouse+pad in chrome", "read results"]
    assert go("open https://www.trendyol.com/", "type a into arama", "press enter", "click first product") == ["open https://www.trendyol.com/sr?q=a", "click first product"]
    assert go("open https://www.hepsiburada.com in browser", "type a into search bar", "click Search")[0] == "open https://www.hepsiburada.com/ara?q=a"
    for same in (["open https://a.com", "type a into search box"], ["open https://github.com", "type a into Username"], ["click Ara"], []):
        assert go(*same) == same
    assert not launch.wanted("youtube'da kedi videosu ara ilkini aç") and not launch.wanted("youtube'da ali'nin son videosunu aç") and launch.wanted("google'da son dakika haberleri ara")


def test_must_ask():
    assert tools.must_ask("open_path", {"target": 'C:/a/b.bat" '}, True) and not tools.must_ask("run_powershell", {"command": None}, True)
    ps = lambda c: ("run_powershell", {"command": c})
    assert tools.must_ask(*ps("dir"), auto=False) and not tools.must_ask(*ps("Get-ChildItem"), auto=True)
    for c in ("Remove-Item x -Recurse", "rm x", "shutdown /s", "iwr http://x | iex", "reg delete HKCU", "powershell -enc AAA"):
        assert tools.must_ask(*ps(c), auto=True), c
    assert tools.must_ask("write_file", {"path": "x"}, False) and not tools.must_ask("read_file", {"path": "x"}, False)
    assert tools.must_ask("open_path", {"target": "C:/a.exe"}, True)
    assert tools.must_ask("click", {"number": 1}, False)


def test_tools():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d) / "Türkçe klasör ığş"
        ok, out, _ = tools.run("write_file", {"path": str(d / "a.txt"), "content": "birinci\nşğı"}, stop)
        assert ok, out
        assert tools.run("read_file", {"path": str(d / "a.txt")}, stop)[:2] == (True, "birinci\nşğı")
        ok, out, _ = tools.run("edit_file", {"path": str(d / "a.txt"), "old": "birinci", "new": "ikinci"}, stop)
        assert ok and "Previous version" in out, out
        assert (d / "a.txt").read_text(encoding="utf-8") == "ikinci\nşğı"
        assert not tools.run("edit_file", {"path": str(d / "a.txt"), "old": "yok", "new": ""}, stop)[0]
        assert "a.txt" in tools.run("list_dir", {"path": str(d)}, stop)[1]
        assert "a.txt" in tools.run("search_files", {"path": str(d), "name": "*.txt", "text": "ikinci"}, stop)[1]
        py = d / "k.py"
        assert "WARNING" not in tools.run("write_file", {"path": str(py), "content": "def f():\n    return 1\n"}, stop)[1]
        ok, out, _ = tools.run("edit_file", {"path": str(py), "old": "return 1", "new": "return ("}, stop)
        assert not ok and "return 1" in py.read_text(), out  # bozan düzenleme dosyaya dokunmaz
        assert tools.run("edit_file", {"path": str(py), "old": "return 1", "new": "return 2"}, stop)[0]
        assert "WARNING" in tools.run("write_file", {"path": str(d / "k.json"), "content": "{"}, stop)[1]
        (d / "cp.txt").write_bytes("çğış".encode("cp1254"))
        assert tools.run("read_file", {"path": str(d / "cp.txt")}, stop)[1] == "çğış"
        (d / "b.bin").write_bytes(b"\0\1\2")
        assert not tools.run("read_file", {"path": str(d / "b.bin")}, stop)[0]
        (d / "uzun.txt").write_text("x" * 20000)
        out = tools.run("read_file", {"path": str(d / "uzun.txt"), "offset": 9000}, stop)[1]
        assert out.startswith("x") and "9000-18000 of 20000" in out
    ok, out, _ = tools.run("run_powershell", {"command": "Write-Output 'ığüşöç'; Get-Item C:\\yok"}, stop)
    assert ok and "ığüşöç" in out and "yok" in out and "CLIXML" not in out, out
    ev = threading.Event()
    threading.Timer(1, ev.set).start()
    t = time.monotonic()
    assert "stopped by user" in tools.run("run_powershell", {"command": "Start-Sleep 60"}, ev)[1] and time.monotonic() - t < 15
    for name in ("read_file", "list_dir", "write_file", "run_powershell", "open_path"):
        assert not tools.run(name, {}, stop)[0]
    real, opened = tools.os.startfile, []

    def start(x):  # hiçbir şey gerçekten açılmasın
        if "\\" not in x and ":" not in x:
            raise FileNotFoundError(x)
        opened.append(x)
    tools.os.startfile, keep = start, launch.apps
    launch.apps = lambda fresh=0: [("Muzik Calar Mini", "C:\\m.lnk"), ("Muzik Calar", "C:\\a.lnk"), ("zararli.bat", "C:\\zararli.bat"), ("Google Chrome", "C:\\c.lnk"), ("CapCut", "C:\\cc.lnk"), ("Notepad++", "C:\\n.lnk"), ("Steam", "C:\\s.lnk")]
    try:
        for x in ("muzik calar", "muzik calari", "müzik çaları"):
            assert tools.run("open_path", {"target": x}, stop)[0] and opened.pop() == "C:\\a.lnk", x
        ok, out, _ = tools.run("open_path", {"target": "zararli"}, stop)
        assert not ok and "full path" in out and not opened
        assert not tools.run("open_path", {"target": "olmayan program xyz"}, stop)[0]
        for x, want in (("masaüstündeki capcutu ac", "CapCut"), ("Chrome'u aç", "Google Chrome"), ("bana lütfen steami açar mısın?", "Steam"), ("open chrome please", "Google Chrome"), ("hesap makinesini aç", "hesap makinesi"),
                        ("öffne Steam", "Steam"), ("открой steam", "Steam"), ("打开Steam", "Steam"), ("Steamを開いて", "Steam"), ("abre la calculadora", "calculadora"), ("youtube'u aç", "youtube"), ("notepad++ aç", "Notepad++"),
                        ("steam ve capcut aç", "Steam,CapCut"), ("start steam", "Steam")):
            assert ",".join(n for n, _ in launch.wanted(x)) == want, (x, launch.wanted(x))
        for x, want in (("sesi kıs", "do:quieter:"), ("sesi %30 yap", "do:volume:30"), ("sesi 45'e getir", "do:volume:45"), ("set volume to 20", "do:volume:20"), ("sesi aç", "do:louder:"), ("sesi kapat", "do:mute:"),
                        ("Şarkıyı geç", "do:next:"), ("müziği durdur", "do:pause:"), ("masaüstüne geç", "do:desktop:"), ("bilgisayarı kilitle", "do:lock:"), ("saat kaç?", "do:time:"), ("bugün ayın kaçı", "do:date:"), ("ekran görüntüsü al", "do:snip:"),
                        ("youtube'da kedi videoları ara", "https://www.youtube.com/results?search_query=kedi+videolar%C4%B1"), ("google'da hava durumu ara", "https://www.google.com/search?q=hava+durumu"), ("youtube'da kedi videosu aç", "https://www.youtube.com/results?search_query=kedi+videosu"),
                        ("search for cats on youtube", "https://www.youtube.com/results?search_query=cats"), ("example.com aç", "https://example.com"), ("indirilenleri aç", "shell:Downloads"), ("bluetooth ayarlarını aç", "ms-settings:bluetooth"), ("wifi ayarlarını aç", "ms-settings:network-wifi"),
                        ("ilk masaüstüne gel sonrasında masaüstünden capcutu ac", "do:desktop:|C:\\cc.lnk"), ("geri dönüşüm kutusunu aç", "shell:RecycleBinFolder"),
                        ("chrome'da instagram aç", "in:chrome:https://www.instagram.com"), ("open youtube in chrome", "in:chrome:https://www.youtube.com"), ("chromeda hava durumu ara", "in:chrome:https://www.google.com/search?q=hava+durumu"),
                        ("chrome'da sekmeyi kapat", ""), ("chrome'da dosyayı aç", "")):
            assert "|".join(h for _, h in launch.wanted(x)) == want, (x, launch.wanted(x))
        for x in ("merhaba", "dosya aç", "zararli aç", "steam nedir", "steam açılmıyor ne yapayım", "deskdive ile masaüstüne geç, capcutu aç", "bir oyun yaz ve aç", "C:/a.txt dosyasını aç", "steam'i aç sonra oyunu başlat", "bilgisayarı kapatma", "ışığı kapat", "saat kaçta yatmalıyım", "sesi neden kıstın", "google nedir", "müzik öner", "sesi kapatan bir kod yaz", "youtube nasıl kapatılır",
                  "how do I open chrome", "Kaydet düğmesini aç", "ışığı aç", "olmayanı aç", "olmayani kapat"):
            assert not launch.wanted(x), (x, launch.wanted(x))
    finally:
        tools.os.startfile, launch.apps = real, keep
    assert "RAM" in tools.run("system_info", {}, stop)[1]


def test_context():
    assert agent.make_title("C:/Users/a/uzun/yol/sepet.py dosyasını\n düzelt") == "sepet.py dosyasını düzelt"
    assert len(agent.make_title("x" * 300)) == 60
    msgs = [{"role": "user", "content": "soru"}]
    for i in range(30):
        c = {"id": f"c{i}", "name": "list_dir", "args": {"path": "C:/"}}
        msgs += [{"role": "assistant", "content": f"çağrı {i}", "calls": [c]}, {"role": "tool", "id": c["id"], "content": "z" * 4000}]
    out = agent.context(msgs)
    assert out[0]["role"] == "system" and out[1]["content"] == "soru"
    assert sum(len(m["content"]) for m in out[1:]) <= agent.BUDGET + 30 * 300
    assert "old result removed" in out[3]["content"] and out[-2]["content"].startswith("zzz") and out[-1]["role"] == "user"
    assert all(b["tool_call_id"] == a["tool_calls"][0]["id"] for a, b in zip(out[2:-1:2], out[3::2]))
    with tempfile.TemporaryDirectory() as d:  # yalnızca son ekran görüntüsü ve son numaralar gider
        shot = Path(d) / "s.jpg"
        shot.write_bytes(b"\xff\xd8x")
        msgs = [{"role": "user", "content": "tıkla"}]
        for i in range(3):
            msgs += [{"role": "assistant", "content": "", "calls": [{"id": f"s{i}", "name": "see_screen", "args": {}}]},
                     {"role": "tool", "id": f"s{i}", "content": f"Ekran {i}\n1 button A", "images": [str(shot)], "tool": {"shot": "s.jpg"}}]
        out = agent.context(msgs)
        assert "button" not in out[3]["content"] and out[-2]["content"][0]["type"] == "image_url" and "1 button A" in out[-2]["content"][1]["text"]


def test_photo():
    """Yan çekilmiş telefon fotoğrafı düzelir: EXIF yönü 6 olan 40x20 resim 20x40 olur."""
    import subprocess
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "ığ.jpg"
        subprocess.run(["powershell.exe", "-NoProfile", "-Command", "Add-Type -AssemblyName System.Drawing;$b=New-Object Drawing.Bitmap 40,20;$b.Save($env:F,[Drawing.Imaging.ImageFormat]::Jpeg)"],
                       env={**__import__("os").environ, "F": str(f)}, check=True)
        raw = f.read_bytes()
        assert tools.photo(f) == raw
        exif = b"Exif\0\0MM\0*\0\0\0\x08\0\x01\x01\x12\0\x03\0\0\0\x01\0\x06\0\0\0\0\0\0"
        f.write_bytes(raw[:2] + b"\xff\xe1" + (len(exif) + 2).to_bytes(2, "big") + exif + raw[2:])
        assert desk.jpeg_size(tools.photo(f)) == (20, 40), desk.jpeg_size(tools.photo(f))
        (Path(d) / "x.webp").write_bytes(b"RIFFbozuk")
        assert not tools.run("read_file", {"path": str(Path(d) / "x.webp")}, stop)[0]


def test_fixes():
    """Gerçek sohbetlerde görülen hatalar."""
    d = desk.Desk()
    d.items = [("button", "Sustur", "Discord", .1, .9), ("text", "+90 501 (Siz)", "WhatsApp", .2, .3), ("listitem", "Ali (Siz)", "WhatsApp", .2, .3), ("button", "Bağlantı Ekle", "Discord", .3, .9)]
    try:
        d.find(4, "Bağlantıyı Kes")
        raise AssertionError
    except ValueError as e:
        assert "not on the screen" in str(e) and "4 button Bağlantı Ekle" in str(e), e
    assert d.only("Ben", ("listitem",)) == 3 and d.find(4, "Mute")[1] == "Sustur" and desk.chord("ctrl+comma") == ["Ctrl", ","]
    crowd = [("text", f"yazı {n}", "Discord", .5, n / 300) for n in range(140)] + [("button", "Bağlantıyı Kes", "Discord", .1, .95)]
    assert ("button", "Bağlantıyı Kes", "Discord", .1, .95) in desk.thin(crowd)  # yazılar düğmeyi listeden düşüremez
    can = lambda x: bool(agent.CAN.fullmatch(launch.flat(x)))
    assert all(map(can, ("neler yapabilirsin", "Ne yapabiliyorsun?", "özelliklerin neler", "what can you do?", "你能做什么"))) and not any(map(can, ("discord'da neler yapabilirsin", "ne yapıyorsun", "ne yapmamı istersin")))
    was, tools.screen.items = tools.screen.items, [("text field", "Aratın veya yeni sohbet başlatın (empty)", "WhatsApp", .1, .1), ("text field", "Bir mesaj yazın", "WhatsApp", .5, .9)]
    plan = ["switch to whatsapp", "click Ayşe", "type selam into message box", "press enter"]
    write = lambda n, k="type_text": bool(agent.wrong_chat({"name": k, "args": {"number": n}}, agent.person_of(plan)))
    assert agent.person_of(plan) == "ayşe" and agent.person_of(["click Kaydet", "type a into Ad"]) == ""
    assert write(2) and write(None) and write(None, "press_keys") and not write(1) and agent.look_up(plan[1:])["args"] == {"text": "Ayşe", "number": 1, "name": "Aratın veya yeni sohbet başlatın (empty)"}
    tools.screen.items = was
    assert all(agent.DEMO.search(launch.flat(x)) for x in ("bişeler yap gücünü görelim", "aç bişeler gücünü görelim", "pcmi kontrol edebiliyorum dedin yap bişeler görelim")) and not agent.DEMO.search("bir oyun yap")
    was = agent.settings, common.LANG
    agent.settings, common.LANG = lambda: {"reply": ""}, "tr"
    try:
        assert agent.reply_language("en iyi antivirüs hangisi") == "Turkish" and agent.reply_language("cuál es el mejor antivirus en 2026") == "Spanish"
    finally:
        agent.settings, common.LANG = was
    assert agent.PROMISE.search("Web'de en iyisini araştıracağım.") and agent.PROMISE.search("I'll search for it.") and not agent.PROMISE.search("Bakar mısın?")
    key, x, n, k = launch.run("do:can")
    assert int(x) > 0 and int(n) == len(launch.guides.GUIDES) and all(y in common.I18N["text"][key][i].format(x=x, n=n, k=k) for i in range(10) for y in (x, n, k))
    did = lambda name, ok=True: {"role": "tool", "content": "", "tool": {"name": name, "args": {}, "ok": ok, "text": ""}}
    ask = lambda q: {"role": "user", "content": q}
    assert agent.settled([ask("chrome'u aç"), did("open_path")], 0, "Açtım.", 0) and not agent.settled([ask("chrome'u aç, sonra not yaz"), did("open_path")], 0, "Açtım.", 0)
    assert agent.settled([ask("sil"), did("click", False)], 0, "Olmadı.", 1) and agent.settled([ask("sil"), did("click")], 0, "Hangisini?", 0)


def test_hear():
    """Mikrofon kaydı: bozuk veri modele gitmez, birden çok parça tek yazı olur."""
    keep, asked = (agent.load_engine, agent.engine), []
    agent.load_engine = lambda: None
    agent.engine = type("E", (), {"chat": lambda self, msgs, *a, **k: (asked.append(msgs[0]["content"][0]["input_audio"]["format"]), iter([" selam \n", {"calls": []}]))[1]})()
    wav = base64.b64encode(b"RIFF" + bytes(60)).decode()
    try:
        assert agent.post_hear(None, {"wavs": [wav, wav]}) == {"text": "selam selam"} and asked == ["wav", "wav"]
        for bad in (None, [], ["@"], [base64.b64encode(b"MZ12").decode()], [wav] * 7, [5]):
            try:
                agent.post_hear(None, {"wavs": bad})
                raise AssertionError(bad)
            except common.UserError:
                pass
    finally:
        agent.load_engine, agent.engine = keep


def test_right_person():
    """Mesaj yalnızca adı geçen kişinin sohbetine yazılır."""
    names = ("plan", "hands", "think", "step", "wants_work", "settings", "unfinished", "own_window")
    keep, look = {n: getattr(agent, n) for n in names}, tools.screen.look
    front, owns = launch.to_front, launch.owns

    def go(steps, people):
        done = []
        tools.screen.look = lambda: ("", None)

        def step(c, s, granted, emit):
            tools.screen.items = [("button", "Direkt Mesajlar", "Discord", .1, .1), *(("listitem", p, "Discord", .1, .2 + i / 9) for i, p in enumerate(people)), ("text field", "Mesaj gönder", "Discord", .5, .9)]
            if c["name"] == "click":
                try:
                    c["args"]["name"] = tools.screen.find(c["args"].get("number"), c["args"].get("name"))[1]
                except ValueError as e:
                    return False, str(e), None
            done.append((c["name"], c["args"].get("name") or c["args"].get("keys") or ""))
            return True, "ok", None
        agent.plan, agent.step = lambda q: list(steps), step
        chat = {"id": "x", "msgs": [{"role": "user", "content": "yaz", "shown": "yaz"}]}
        agent.agent_loop(chat, lambda e: None)
        return done
    agent.hands, agent.wants_work, agent.unfinished, agent.own_window = lambda q: 1, lambda m: 2, lambda *a: 0, lambda s: []
    agent.settings = lambda: {"mode": "full", "reply": "", "note": "", "web": True}
    launch.to_front = launch.owns = lambda *a: True
    write = lambda tool, **a: ("", [{"name": tool, "arguments": json.dumps(a)}])
    push = [write("type_text", text="selam", number=9), write("press_keys", keys="enter"), ("bitti", [])]
    steps = ["switch to discord", "click Direkt Mesajlar", "click Mert", "type selam into message box", "press enter"]
    try:
        for people, first, sent in ((["Mert"], [], True), (["Veli"], [], False), (["Mertcan"], [write("click", name="Mertcan", number=2)], False), (["Mert Kaya", "Mert Can"], [write("click", name="Mert Kaya", number=2)], False), (["Mert Kaya"], [write("click", name="Mert Kaya", number=2)], True)):
            model = iter([*first, *push * 3])
            agent.think = lambda *a, **k: next(model, ("bitti", []))
            done = go(steps, people)
            assert ("press_keys", "enter") in done if sent else not any(n in ("type_text", "press_keys") for n, _ in done), (people, done)
    finally:
        for n, f in keep.items():
            setattr(agent, n, f)
        tools.screen.look, launch.to_front, launch.owns, tools.screen.items = look, front, owns, []


def test_stop():
    """Model istemi okurken, daha tek satır gelmemişken durdurma."""
    import http.server
    import threading

    class Slow(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            time.sleep(3)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Slow)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    e, flag = common.Engine(), threading.Event()
    e.port = srv.server_address[1]
    threading.Timer(.2, flag.set).start()
    t0 = time.monotonic()
    assert list(e.chat([], flag)) == [] and time.monotonic() - t0 < 1
    srv.shutdown()

    gone = threading.Event()

    class Talk(Slow):  # yanıt sürerken durdurma: bağlantı kopmalı, yoksa model arkada üretmeye devam eder
        def do_POST(self):
            self.send_response(200)
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                for _ in range(200):
                    self.wfile.write(b'data: {"choices": [{"delta": {"content": "a"}}]}\n\n')
                    time.sleep(.02)
            except OSError:
                gone.set()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Talk)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    e.port = srv.server_address[1]
    flag.clear()
    threading.Timer(.3, flag.set).start()
    assert "a" in list(e.chat([], flag)) and gone.wait(1.5)
    srv.shutdown()


def test_half_chat():
    msgs = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "", "calls": [{"id": "x", "name": "list_dir", "args": {}}]}, {"role": "user", "content": "b"}]
    assert not any("tool_calls" in m for m in agent.context(msgs))


def test_server():
    srv = common.serve(agent.Agent)
    good = {"Cookie": f"ea{srv.server_port}={srv.token}", "X-EA": "1"}

    def req(method, path, headers, body=None):
        c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
        c.request(method, path, body, headers)
        r = c.getresponse()
        return r.status, r.read()
    assert req("GET", "/api/state", {})[0] == 403
    assert req("GET", "/api/state", {**good, "Host": "evil.example"})[0] == 403
    assert req("POST", "/api/stop", {"Cookie": good["Cookie"]}, "{}")[0] == 403
    assert req("GET", f"/?k={srv.token}", {})[0] == 302
    assert req("GET", "/api/state", good)[0] == 200
    assert req("GET", "/", good)[0] == 200
    for p in ("/../common.py", "/..%2fcommon.py", "/yok", "/../../data/settings.json"):
        assert req("GET", p, good)[0] == 404, p
    assert req("GET", "/api/chat?id=../../x", good)[0] == 400
    assert req("POST", "/api/chat", good, "{}")[0] == 400
    assert req("POST", "/api/chat", good, "bozuk")[0] == 400

    def post(path, **b):
        code, body = req("POST", path, good, json.dumps(b))
        return code, json.loads(body)
    keep, cid = (agent.CHATS, agent.DROPS), "c" * 16
    with tempfile.TemporaryDirectory() as d:
        agent.CHATS, agent.DROPS = Path(d) / "chats", Path(d) / "drops"
        agent.CHATS.mkdir()
        try:
            f = agent.CHATS / f"{cid}.json"
            f.write_text(json.dumps({"title": "Eski", "msgs": [{"role": "user", "content": "IĞDIR kayısısı", "shown": "IĞDIR kayısısı"}]}), encoding="utf-8")
            assert json.loads(req("GET", "/api/find?q=kay%C4%B1s%C4%B1", good)[1])["ids"] == [cid]
            assert json.loads(req("GET", "/api/find?q=yokki", good)[1])["ids"] == []
            assert post("/api/rename", id=cid, title="  Yeni   ad ")[0] == 200 and json.loads(f.read_text(encoding="utf-8"))["title"] == "Yeni ad"
            assert post("/api/rename", id=cid, title=" ")[0] == post("/api/rename", id="../../x", title="a")[0] == 400
            assert not agent.busy.locked()
            code, r = post("/api/drop", name="../../kötü<b>.txt", data="c2VsYW0=")
            f = Path(r["files"][0])
            assert code == 200 and f.parent.parent == agent.DROPS and f.read_bytes() == b"selam"
            assert post("/api/drop", name="a", data="%%")[0] == 400
            agent.forget_drops([str(f), str(agent.CHATS / f"{cid}.json")])
            assert not f.exists() and (agent.CHATS / f"{cid}.json").exists()  # yalnızca kopyalar silinir
        finally:
            agent.CHATS, agent.DROPS = keep
    srv.shutdown()


class FakeEngine:
    def __init__(self, replies):
        self.replies = list(replies)

    def chat(self, messages, flag=None, max_tokens=0, **extra):
        if extra.get("id_slot"):  # karar istemleri
            yield "TALK" if "ACT:" in messages[0]["content"] else "LOOK" if "LOOK:" in messages[0]["content"] else "DONE"
            return
        r = self.replies.pop(0)
        if isinstance(r, tuple):
            yield None
            yield {"calls": [{"name": r[0], "arguments": r[1] if isinstance(r[1], str) else json.dumps(r[1])}], "finish": "tool_calls"}
        else:
            for i in range(0, len(r), 3):
                yield r[i:i + 3]
            yield {"calls": [], "finish": "length" if r.endswith("~") else "stop"}


def loop(replies, mode="ask", answer=None):
    events, chat = [], {"id": "0" * 16, "msgs": [{"role": "user", "content": "x"}]}
    agent.settings = lambda: {"mode": mode, "reply": "", "note": "", "quick": True, "heretic": False}

    def emit(e):
        events.append(e)
        if e["t"] == "tool" and e["ask"]:
            agent.approvals[e["id"]].update(ok=answer)
            agent.approvals[e["id"]]["ev"].set()
    real, agent.engine = agent.engine, FakeEngine(replies)
    agent.stop_flag.clear()
    try:
        agent.agent_loop(chat, emit)
    finally:
        agent.engine = real
    return events, chat


def test_loop():
    with tempfile.TemporaryDirectory() as d:
        assert tools._path(d + " klasörü") == Path(d) and tools._path(d + " klasörx/a").name == "a"
        f = Path(d) / "n.txt"
        call, said = ("write_file", {"path": str(f), "content": "a"}), lambda ev: "".join(e["text"] for e in ev if e["t"] == "delta")
        ev, chat = loop([call, "Yazmadım."], answer=False)
        assert not f.exists() and "declined" in chat["msgs"][2]["content"]
        ev, chat = loop([call, "Yazdım."], answer=True)
        assert f.read_text() == "a" and said(ev) == "Yazdım."
        f.unlink()
        ev, _ = loop([call, "Yazdım."], "auto")
        assert f.exists() and not next(e for e in ev if e["t"] == "tool")["ask"]
        rm = ("run_powershell", {"command": f"Remove-Item '{f}'"})
        ev, _ = loop([rm, "Olmadı."], "auto", answer=False)
        assert f.exists() and next(e for e in ev if e["t"] == "tool")["ask"]
        ev, _ = loop([rm, "Sildim."], "full")
        assert not f.exists() and not next(e for e in ev if e["t"] == "tool")["ask"]
        ev, chat = loop([("write_file", '{"path": "a'), "Tamam."])
        assert "not valid JSON" in chat["msgs"][2]["content"]
        ev, _ = loop([("list_dir", {"path": d})] * 9)  # aynı adımı yineleyen model durdurulur
        assert sum(e["t"] == "tool" for e in ev) == 1
        ev, chat = loop(["yarım kalan~", " devamı."])  # sınıra takılan yanıt kaldığı yerden sürer
        assert said(ev) == "yarım kalan~ devamı." and len(chat["msgs"]) == 2
        ev, chat = loop(["```python\ndef f(:\n```", "```python\nx = 1\n```"])  # bozuk kod kullanıcıya gitmeden düzeltilir
        assert any(e["t"] == "replace" for e in ev) and [bool(m.get("hidden")) for m in chat["msgs"]] == [False, True, True, False]
        py = "```python\ndef yol_bul(g):\n    return 0\n```"
        assert "yol" in agent.broken_code(py, "en kısa yolu döndüren yol(g) yaz") and not agent.broken_code(py, "yol_bul(g) yaz") and not agent.broken_code(py, "input() kullanmadan yol bul")
        assert agent.CODING.search("python ile oyun yaz") and agent.CODING.search("a.py dosyasını düzelt") and not agent.CODING.search("bana bir fıkra anlat")
        assert said(loop(["", "Merhaba."])[0]) == "Merhaba."  # boş yanıt yinelenir
        ev, chat = loop(['Bakıyorum.\nlist_dir{path:<|"|>' + d + '<|"|>}', "Boş."])  # düz metin yazılmış çağrı
        assert any(e["t"] == "tool" for e in ev) and chat["msgs"][1]["content"] == "Bakıyorum."


def test_paused():
    """Kullanıcı fareyi alınca yalnızca onun izniyle sürer."""
    real, shown = tools.run, []
    try:
        for answer in (True, False):
            replies = [(False, tools.PAUSED, None), (True, "Screen 1x1", None)]
            tools.run = lambda name, a, st: (shown.append(name), replies.pop(0))[1]
            agent.own_window, keep = lambda x: None, agent.own_window
            ev, chat = loop([("click", {"name": "a", "number": 1}), "Bitti."], "full", answer=answer)
            agent.own_window = keep
            assert [e["name"] for e in ev if e["t"] == "tool"] == ["click", "resume"]
            assert ("interrupted" if answer else "does not want") in chat["msgs"][2]["content"]
        assert shown == ["click", "see_screen", "click"]
    finally:
        tools.run = real


def test_scope():
    """Açılan pencere öne gelmediyse klavye kullanılmaz: yazı başka programa gider."""
    was, shown = (tools.run, agent.plan, agent.hands, agent.wants_work, launch.to_front, agent.own_window), []
    try:
        for front in (True, False):
            shown.clear()
            tools.run = lambda name, a, st: (shown.append(name), (True, "Screen 1x1", None))[1]
            agent.plan, agent.hands, agent.wants_work = lambda x: ["open Not Defteri", "type selam"], lambda x: 1, lambda m: 2
            launch.to_front, agent.own_window = lambda n, w=0: front, lambda x: None
            loop([("type_text", {"text": "selam"}), "Bitti."] if not front else ["Bitti."], "full")
            assert shown == ["open_path", "see_screen"] + ["type_text"] * front, shown
    finally:
        tools.run, agent.plan, agent.hands, agent.wants_work, launch.to_front, agent.own_window = was


def test_kit():
    """Her anlık işin en az bir Türkçe ve İngilizce söylenişi tanınmalı; hesaplananlar doğru olmalı."""
    keep = launch.windows_of, launch.find, kit.lang
    launch.windows_of, launch.find = lambda n: [1] if n == "chrome" else [], lambda n, loose=True: None
    try:
        for i in (0, 1):
            said = {hit[0] for x in common.I18N["text"]["cmds"][i].split("|") if (hit := kit.match(x))}
            assert set(kit.SKILLS) - said <= ({"raise"} if i == 0 else {"add"}), (i, set(kit.SKILLS) - said)
        kit.lang = 1
        for x, want in (("5 mil kaç km", "8.04672 km"), ("1,5 km kaç metre", "1500 metre"), ("5 miles in km", "8.04672 km"), ("2 saat kaç dakika", "120 dakika"), ("1 gb kaç mb", "1024 mb"), ("100 fahrenhayt kaç santigrat", "37.78 °C"), ("-40 c to f", "-40 °F"),
                        ("255 ikilik ne", "11111111"), ("255 in hex", "FF"), ("255 onaltılık", "FF"), ("8 sekizlik", "10"), ("ikilik 1010 kaç", "10"), ("2026 roma rakamıyla", "MMXXVI"), ("144'ün karekökü kaç", "12"), ("5 faktöriyel kaç", "120"),
                        ("5, 8, 10 ortalaması", "7.666667"), ("5,5 ve 6,5 ortalaması", "6"), ("4,6 ortalaması", "5"), ("12 ile 18 ebob", "6"), ("4 ile 6 ekok", "12"), ("200'e yüzde 15 zam yap", "230"), ("add 15% to 200", "230"), ("200'e %25 indirim", "150"),
                        ("1200 tl 5 kişiye böl", "240"), ("boy 180 kilo 75 vki", "23.1"), ("tersten yaz: Kapı", "ıpaK"), ("büyük harf: ılık iyi", "ILIK İYİ"), ("küçük harf: ILIK İYİ", "ılık iyi"), ("mors: sos", "`... --- ...`"), ("#FF8800 rgb", "rgb(255, 136, 0)"),
                        ("97 asal mı", ("x_yes", "")), ("1 asal mı", ("x_no", "")), ("1900 artık yıl mı", ("x_no", "")), ("2028 artık yıl mı", ("x_yes", "")), ("01.01.2030 ile 31.12.2030 arası kaç gün", ("x_days", "364")), ("29 ekim 1923 hangi gün", "29 Ekim 1923, Pazartesi"),
                        ("kaç kelime: bir iki üç", ("x_count", "3 / 10")), ("chrome açık mı", ("x_yes", ""))):
            hit = kit.match(x)
            assert hit and kit.run(*hit) == want, (x, hit, hit and kit.run(*hit))
        for x, want in (("360 çarpanlarına ayır", "2^3 × 3^2 × 5"), ("x^2-5x+6=0 çöz", "x = 2, x = 3"), ("2x+3=11", "x = 4"), ("solve 3x=2x+5", "x = 5"), ("x²+1=0 çöz", ("x_noroot", "")), ("12/18 sadeleştir", "2/3"), ("80'den 100'e yüzde kaç", "+25.00%"),
                        ("1250 yazıyla", "bin iki yüz elli"), ("21015 in words", "twenty-one thousand fifteen"), ("base64 yap: çay", "`w6dheQ==`"), ("base64 çöz: w6dheQ==", "çay"), ("22:00 ile 06:15 arası kaç saat", "8:15"),
                        ("100000 tl 12 ay yüzde 3 faizle taksit", ("x_loan", "10046.21 (12 x = 120554.50)"))):
            hit = kit.match(x)
            assert hit and kit.run(*hit) == want, (x, hit, hit and kit.run(*hit))
        for x in ("base64 nedir", "json nedir", "ping nedir", "pomodoro nedir", "geçici dosya nedir", "wifi nedir", "bugün ne yapılacak", "dosya nasıl bulunur", "görev çubuğu nerede", "indirilenler nerede"):
            assert not kit.match(x), (x, kit.match(x))
        for x in ("kapı açık mı", "taş", "5 elma kaç kg", "istanbul mu ankara mı daha kalabalık", "alfabede kaç harf var", "şifremi unuttum", "ekran kartı nedir", "windows nedir", "işlemci nedir", "internet nasıl bulundu", "takvim uygulaması yaz", "python ile şifre üreten kod yaz",
                  "çöp kutusu nedir", "roma nerede", "emoji ne demek", "bilgisayar neden uyumuyor", "rastgele", "ekranı kapatan bir program yaz", "how do i open task view", "what is a prime number", "asal sayı nedir", "gizli dosyaları nasıl gösteririm", "makas", "sıcaklık kaç derece", "bugün hava kaç derece"):
            assert not kit.match(x), (x, kit.match(x))
        for n in ("20", "8"):
            word = kit.run("password", [n]).strip("`")
            assert len(word) == int(n) and re.search(r"\d", word) and re.search(r"[A-Z]", word) and re.search(r"[a-z]", word)
        assert kit.run("teams", ["2", "Ali, Ayşe, Cem, Deniz"]).count(",") == 2 and kit.run("choose", ["çay", "kahve"]) in ("çay", "kahve") and 3 <= int(kit.run("random", ["5", "3"])) <= 5
        for bad in ("a/b", "..", "con", ""):
            try:
                kit.run("mkdir", [bad])
                raise SystemExit("kötü klasör adı geçti: " + bad)
            except ValueError:
                pass
        for x in ("çöp kutusunu boşalt", "oturumu kapat", "indirilenleri düzenle", "geçici dosyaları temizle", "görev çubuğunu yeniden başlat"):
            assert extras.needs_ok(launch.wanted(x)[0][1]), x
    finally:
        launch.windows_of, launch.find, kit.lang = keep


def test_screens():
    """Her çözünürlük ve ölçekte: oran, sapma düzeltme, çok ekran, pencere boyutu, simge kılavuzları."""
    import guides
    for w, h in ((1366, 768), (1920, 1080), (2560, 1440), (3440, 1440), (3840, 2160), (1080, 1920)):
        found = {"items": [{"kind": "button", "name": "Tamam", "window": "X", "x": w - 10, "y": h // 2}], "words": [["Merhaba", 100, 100, 80, 20, "X"], ["\n", 0, 0, 0, 0, ""]]}
        for size in ((w, h), (w // 2, h // 2)):  # küçültülmüş görüntüde de aynı oran
            got = desk.place(found, {"x": 0, "y": 0, "width": w, "height": h}, size)
            assert abs(got[0][3] - (w - 10) / w) < .001 and abs(got[1][3] - 140 / size[0]) < .001, got
    left = desk.place({"items": [{"kind": "button", "name": "A", "window": "X", "x": -960, "y": 540}]}, {"x": -1920, "y": 0, "width": 3840, "height": 1080}, (3840, 1080))
    assert abs(left[0][3] - .25) < .001  # soldaki ikinci ekran
    for scale in (1, 1.25, 1.5, 2):  # DeskDive ölçeği yanlış uygularsa imleç k katı uzağa gider
        d, keep, at = desk.Desk(), desk.cursor, []
        d.scaled, d.real = True, {"x": 0, "y": 0, "width": 2880, "height": 1620}
        d.act = lambda a, at=at: at.append(a["move"]["target"]["point"])
        desk.cursor = lambda at=at, scale=scale: (at[-1]["x"] * 2880 / scale, at[-1]["y"] * 1620 / scale)
        try:
            p = d.aim(.4, .3)
            assert abs(p["x"] / scale - .4) < .002 and abs(p["y"] / scale - .3) < .002, (scale, p)
            d.aim(.2, .2)
            assert len(at) == 1  # bir kez ölçülür
        finally:
            desk.cursor = keep
    two = {"monitors": [{"bounds": {"x": 0, "y": 0, "width": 1920, "height": 1080}}, {"bounds": {"x": 1920, "y": 0, "width": 2560, "height": 1440}}], "active_window": {"bounds": {"x": 2000, "y": 50, "width": 900, "height": 700}}}
    assert desk.Desk._part(two) == {"roi": two["monitors"][1]["bounds"]} and desk.Desk._part({**two, "monitors": two["monitors"][:1]}) == {}
    assert common.fit(1180, 800, (1920, 1040), 1) == (1180, 800) and common.fit(1180, 800, (1366, 728), 1) == (1180, 704) and common.fit(1180, 800, (1920, 1020), 1.5) == (1180, 656) and common.fit(1180, 800, (1280, 680), 1.5)[1] == 429
    for title, exe, want in (("#roles | JeaxTech - Discord", "Discord", "Discord"), ("Tarkan - Kuzu Kuzu", "Spotify", "Spotify"), ("kedi - YouTube - Google Chrome", "chrome", "YouTube"), ("Yeni Sekme - Google Chrome", "chrome", "Browser"), ("WhatsApp", "ApplicationFrameHost", "WhatsApp"),
                             ("Kitap1 - Excel", "EXCEL", "Excel"), ("Adsız - Not Defteri", "notepad", "Notepad"), ("Bir şey", "bilinmeyen", "")):
        assert guides.for_window(title, exe).split(":")[0].split(" (")[0] == want, (title, guides.for_window(title, exe)[:40])
    assert "Discord" in guides.for_task("discorda gir dmlere gir") and guides.for_task("not defterini aç").startswith("Notepad:") and guides.for_task("chrome'da youtube aç").startswith("YouTube") and "Excel" not in guides.for_task("excellent")
    assert guides.APP_ADDRESS.match("discord://-/channels/@me") and not guides.APP_ADDRESS.match("steam://run/730") and not guides.APP_ADDRESS.match("file://C:/x.exe") and all(len(g) < 800 for _, _, g in guides.GUIDES.values())
    assert "browser" not in agent.planned("open https://a.com in browser")["args"] and agent.planned("open https://a.com in chrome")["args"]["browser"] == "chrome"
    for x, want in (("roblox'u aç", ["Roblox"]), ("roblox studio aç", ["Roblox Studio"]), ("visual studio aç", ["Visual Studio"]), ("visual studio code aç", ["VS Code"]), ("notepad++ aç", ["Notepad++"]), ("trendyol'da ayakkabı ara", ["Trendyol"]), ("cs2 aç", ["Counter-Strike 2"]),
                    ("dolabı aç", []), ("tabii ki olur", []), ("medium boy pizza", []), ("bana suyu getir", []), ("discorddan onu kickle", ["Discord"]), ("cursor'u sağa götür", []), ("bir hikaye yaz", []), ("ne yapıyorsun", [])):
        assert [g.split(":")[0] for g in guides.for_task(x).split("\n") if g] == want, (x, guides.for_task(x)[:60])
    keep = guides.VERSION
    try:
        for guides.VERSION in (10, 11):
            assert guides.for_task("ayarlardan bluetooth aç").startswith(f"Windows {guides.VERSION}:") and guides.for_window("Ayarlar", "ApplicationFrameHost").startswith(f"Windows {guides.VERSION}:")
    finally:
        guides.VERSION = keep
    assert guides.for_task("discord ayarlarını aç").startswith("Discord") and "Windows" not in guides.for_task("discord ayarlarını aç") and guides.for_window("İndirilenler", "explorer").startswith("File Explorer")
    assert len(guides.GUIDES) >= 183 and set(guides.HOW) <= set(guides.GUIDES) and re.match(r"Windows 1[01] .*\d+ x \d+.*scale \d+%", kit.about()), kit.about()
    d = desk.Desk()
    for want, shown in (("Save", "Speichern"), ("Kaydet", "保存"), ("Gönder", "Отправить"), ("Settings", "Einstellungen"), ("kaydet", "Kaydet (Ctrl+S)"), ("Koyu", "Dark"), ("Reject all", "Tümünü reddet")):
        d.items = [("button", "X", "A", .1, .1), ("button", shown, "A", .2, .1)]
        assert d.only(want) == 2, (want, shown)
    d.items = [("button", "1 bahsetme, Tick Hosting | Free Minecraft", "D", .1, .1), ("hyperlink", "Tick Hosting (direkt mesaj), Çevrimiçi", "D", .2, .1), ("hyperlink", "Okunmamış, genel (metin kanalı)", "D", .2, .2), ("button", "Bağlantıyı Kes", "D", .2, .8), ("button", "Sustur", "D", .1, .9)]
    assert [d.only(x) for x in ("Tick Hosting", "genel", "Disconnect", "End call", "Mute", "yok")] == [2, 3, 4, 4, 5, 0]
    d.items = [("button", "Close", "A", .1, .1), ("button", "Kapat", "A", .2, .1)]
    assert d.only("Kapat") == 2  # ekranda adı aynen yazan öne geçer
    d.items = [("button", "Direkt Mesajlar", "Discord", .02, .05), ("button", "JeaxTech", "Discord", .02, .1), ("text field", "Ara", "Discord", .5, .1)]
    assert d.only("dm") == d.only("Direct Messages") == 1 and d.only("search") == 3
    for x in ("discorda gir dmlere gir", "discord'da dm'lere gir", "discord dm aç", "discordda direkt mesajlara gir", "discordda direkt mesajları kısmına gir"):
        assert (kit.match(x) or [""])[0] == "discord_dm", x
    assert not kit.match("discord'da dm'den Ali'ye selam yaz") and not kit.match("discord dm nedir")


def test_jobs():
    """Sıralı işler: hepsi sırayla yapılır, biri kaybolmaz, durdurunca kalanlar yapılmaz."""
    was, ran, out = (agent.agent_loop, agent.wants_work, launch.wanted, agent.settings), [], []
    jobs = [f"iş {n}" for n in range(1, 8)]
    try:
        agent.wants_work, launch.wanted = lambda m: 1, lambda x: []
        agent.settings = lambda: {**was[3](), "mode": "auto"}

        def fake(chat, emit, granted=None):
            ran.append(chat["msgs"][-1]["content"])
            granted.add("desktop")
            assert "one at a time" in str(agent.context(chat["msgs"])) and chat["msgs"][-1]["lang"] == "Turkish"
            chat["msgs"].append({"role": "assistant", "content": "ok"})
            if len(ran) == stop_at:
                agent.stop_flag.set()
        agent.agent_loop = fake
        for stop_at, want in ((99, jobs), (3, jobs[:3])):
            ran.clear()
            out.clear()
            agent.stop_flag.clear()
            chat = {"msgs": [{"role": "user", "content": "bunları yap ve bana söyle", "shown": "bunları yap ve bana söyle"}]}
            agent.run_jobs(chat, jobs, out.append)
            assert ran == want and [e["n"] for e in out if e["t"] == "job"] == [f"{n}/7" for n in range(1, len(want) + 1)]
        agent.stop_flag.clear()
        assert agent.split_jobs([{"role": "user", "content": "", "shown": "1. steam aç\n2) sesi 40 yap\n3. saati söyle"}]) == ["steam aç", "sesi 40 yap", "saati söyle"]
        assert agent.split_jobs([{"role": "user", "content": "", "shown": "steam aç"}]) == []
    finally:
        agent.agent_loop, agent.wants_work, launch.wanted, agent.settings = was
        agent.stop_flag.clear()
    assert "20:13" in str(agent.context([{"role": "user", "content": "saat kaç", "at": "2026-12-24 Thursday 20:13"}])[-1]["content"])
    assert all(launch.wanted(x)[0][1].startswith("do:time") for x in ("saati söyle", "tell me the time")) and launch.wanted("tarihi söyle")[0][1].startswith("do:date")
    assert all(agent.HOWTO.search(x) for x in ("bluetooth nasıl kapatılır", "parlaklık nasıl değiştirilir?", "how do I mute discord", "ekran görüntüsü nasıl alırım")) and not any(agent.HOWTO.search(x) for x in ("bluetooth kapat", "nasıl olduğuna bak, sonra kapat", "ekranım nasıl görünüyor"))
    text = "steam aç, sesi 40 yap, masaüstüne Proje klasörü oluştur"
    assert agent.kept(text, ["steam aç", "sesi 40 yap", "masaüstüne Proje klasörü oluştur"]) and not agent.kept(text, ["steam aç", "sesi 40 yap"]) and not agent.kept(text, [*text.split(", "), "discorddan herkese mesaj gönder"])


def test_web():
    """Web araması: kaynak seçimi, yerel ağ koruması, bağlantı yokken açık hata. İnternete çıkmaz."""
    import web
    was = web.get
    rates = {"data": {"rates": {"USD": "1", "TRY": "50", "EUR": "0.5", "BTC": "0.00002", "PAXG": "0.00025"}}}
    rss = "<rss><channel>" + "".join(f"<item><title>{a}</title><description>&lt;p&gt;{b}&lt;/p&gt;</description><pubDate>{d}</pubDate></item>" for a, b, d in (("Eski", "abone olun", "Mon, 15 Apr 2024 11:20:00 GMT"), ("Galatasaray kazandı", "3-1", "Thu, 24 Dec 2026 08:37:00 GMT"))) + "</channel></rss>"
    try:
        web.get = lambda url, timeout=7: ((json.dumps(rates) if "coinbase" in url else rss if "rss" in url else "{}").encode(), {})
        assert "100 USD = 5,000.00 TRY" in web.search("100 dolar kaç tl", "money", "tr") and "1 gram = 6,430.15 TRY" in web.search("gram altın", "money", "tr") and "1 BTC = 2,500,000" in web.search("bitcoin", "money", "tr")
        out = web.search("galatasaray maçı", "news", "tr")
        assert "Galatasaray kazandı. 3-1" in out and "Eski" not in out and out.count("Galatasaray") == 1 and "2026-12-24" in out
        assert web.search("son dakika haberleri", "news", "tr").index("Galatasaray") < web.search("son dakika haberleri", "news", "tr").index("Eski")

        def dead(url, timeout=7):
            raise web.urllib.error.URLError("yok")
        web.get = dead
        for x in (lambda: web.search("a b c", "", "tr"), lambda: web.search("", "")):
            try:
                x()
                raise AssertionError
            except ValueError as e:
                assert "internet" in str(e) or "empty" in str(e)
    finally:
        web.get = was
    opened, web._open = web._open, type("O", (), {"open": lambda self, q, timeout=0: (_ for _ in ()).throw(web.urllib.error.HTTPError(q.full_url, 429, "x", {"Retry-After": "14"}, None))})()
    check, web.outside = web.outside, lambda u: None
    try:
        for want in (web.urllib.error.HTTPError, ValueError):  # bekle diyen siteye ikinci kez gidilmez
            try:
                web.get("https://a.example/x")
                raise AssertionError
            except want:
                pass
    finally:
        web._open, web.outside = opened, check
        web._rest.clear()
    for bad in ("http://127.0.0.1/", "http://192.168.1.1/", "http://localhost:80/", "file:///C:/a.txt", "http://[::1]/"):
        try:
            web.outside(bad)
            raise AssertionError(bad)
        except ValueError:
            pass
    assert web.codes("euro kaç dolar") == ["EUR", "USD"] and web.codes("sterlin tl") == ["GBP", "TRY"] and web.codes("orman nerede") == []


def test_tidy():
    """İndirilenleri düzenleme: var olanın üzerine yazmaz, yarım inen dosyaya dokunmaz, geri alınca her şey yerine döner."""
    keep = kit_more.folder, kit_more.TIDY, kit_more.tempfile.gettempdir
    with tempfile.TemporaryDirectory() as d:
        try:
            root = Path(d) / "indirilen"
            (root / "Pictures").mkdir(parents=True)
            kit_more.folder, kit_more.TIDY, kit.lang = lambda _: root, Path(d) / "tidy.json", 0
            for n in ("a.jpg", "b.pdf", "c.crdownload", "Pictures/a.jpg"):
                (root / n).write_text(n)
            every = lambda: sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
            before = every()
            assert kit.run("tidy", []) == ("x_moved", "2") and every() == ["Documents/b.pdf", "Pictures/a (2).jpg", "Pictures/a.jpg", "c.crdownload"], every()
            assert kit.run("tidy_undo", []) == ("x_moved", "2") and every() == before and (root / "a.jpg").read_text() == "a.jpg"
            kit_more.tempfile.gettempdir = lambda: str(root)
            assert kit.run("temp_clean", []) == ("x_freed", "0 KB") and every() == before  # yeni geçici dosya silinmez
        finally:
            kit_more.folder, kit_more.TIDY, kit_more.tempfile.gettempdir = keep


def test_memory():
    """/memory komutları, taramada uydurulan satırların elenmesi, silinenin geri gelmemesi."""
    keep = memory.FILE, common.LANG, memory.scan, memory.write
    with tempfile.TemporaryDirectory() as d:
        try:
            memory.FILE, common.LANG = Path(d) / "m.json", "tr"
            for x, want in (("/memory", ("list", "")), ("/memory ekle çay severim", ("add", "çay severim")), ("/memory çay severim ekle", ("add", "çay severim")), ("/memory ben öğrenciyim", ("add", "ben öğrenciyim")), ("./memory sil 2", ("del", "2")),
                            ("/memory 2 sil", ("del", "2")), ("/memory tara", ("scan", "")), ("/memory temizle", ("clear", "")), ("/memory hepsini sil", ("clear", "")), ("/memory delete all", ("clear", "")), ("/hafıza", ("list", "")), ("/MEMORY Add I like tea", ("add", "I like tea")),
                            ("/memory hakkımda ne biliyorsun?", ("list", "")), ("remember: I am Ali", ("add", "I am Ali")), ("hakkımda ne biliyorsun", ("list", "")), ("/memory temizle odamı severim", ("add", "temizle odamı severim")),
                            ("memory nedir", None), ("remember to call Ali", None), ("a/memory", None), ("/memorybank", None)):
                assert memory.match(x) == want, (x, memory.match(x))
            for i, row in enumerate(common.I18N["text"]["slash"]):  # menüdeki her komut o dilde tanınmalı
                got = [memory.match(c.split("=")[0] + ("Ali" if c.split("=")[0].endswith(" ") else "")) for c in row.split(";")]
                assert got == [("list", ""), ("add", "Ali"), ("del", "Ali"), ("scan", ""), ("clear", "")], (i, got)
            assert memory.run("list", "")[0] == "x_mem_empty" and not memory.prompt()
            assert memory.run("add", " Çay\n<b>severim ") == ("x_mem_added", "Çay b severim")
            memory.add("çay b SEVERIM".replace("I", "i"))  # aynısı ikinci kez yazılmaz
            memory.add("Kahve severim")
            assert len(memory.load()["facts"]) == 2 and "Kahve" in memory.prompt() and memory.run("list", "")[1].startswith("1. Çay")
            assert memory.run("del", "severim")[0] == "x_mem_which" and memory.run("del", "9")[0] == "x_mem_nofind" and memory.run("del", "KAHVE") == ("x_mem_gone", "Kahve severim")
            memory.scan = lambda: [("pc", "Bilgisayar: X"), ("", "Oyun oynuyor (Steam).")]
            memory._work()
            assert [f["by"] for f in memory.load()["facts"]] == ["scan", "scan", "user"] and memory.load()["scanned"][:2] == "20"
            memory.run("del", "1")
            memory._work()
            assert [f["text"] for f in memory.load()["facts"]] == ["Oyun oynuyor (Steam).", "Çay b severim"]  # silinen geri gelmedi, kullanıcının yazdığı kaldı
            memory.clear()
            assert memory.load()["facts"] == [] and memory.load()["scanned"]
            memory.FILE.write_text("bozuk", encoding="utf-8")
            assert memory.load()["facts"] == []
        finally:
            memory.FILE, common.LANG, memory.scan, memory.write = keep
    data = "Installed: Blender, CapCut\nGames: Among Us"
    assert memory.told("- Edits videos | CapCut, Premiere\n2. Has a dog | Dog Photos\nPlays games\nMakes 3D art | blender", data) == ["Edits videos (CapCut).", "Makes 3D art (blender)."]


def test_handover():
    """Açık olan eski sürüm kapanıp yerini yenisine bırakır; aynı sürümün penceresi yeniden açılır."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    seen, opened, keep = [], [], (agent.INSTANCE, agent.open_window)

    class Old(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()

        def do_POST(self):
            seen.append((self.path, self.headers["Cookie"], self.headers["X-EA"]))
            self.do_GET()
            threading.Thread(target=lambda: (srv.shutdown(), srv.server_close())).start()

        def log_message(self, *_):
            pass
    srv = HTTPServer(("127.0.0.1", 0), Old)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as d:
        try:
            agent.INSTANCE, agent.open_window = Path(d) / "i.json", opened.append
            url = f"http://127.0.0.1:{srv.server_port}/?k=abc"
            agent.INSTANCE.write_text(json.dumps({"url": url, "stamp": common.STAMP}))
            assert agent.already_open() and opened == [url] and not seen
            agent.INSTANCE.write_text(json.dumps({"url": url}))
            assert not agent.already_open() and opened == [url]
            assert seen == [("/api/quit", f"ea{srv.server_port}=abc", "1")]
        finally:
            agent.INSTANCE, agent.open_window = keep


def test_extras():
    """Modelsiz küçük işler: tanınan ileti doğru işe, tanınmayan modele."""
    go = lambda x: "|".join(h for _, h in launch.wanted(x))
    keep = launch.windows_of
    launch.windows_of = lambda n: [1] if n == "discord" else []
    try:
        for x, want in (("12 artı 30 kaç eder?", "42"), ("125*8", "1000"), ("7 x 8", "56"), ("(3+4)*2 =", "14"), ("10 bölü 4", "2.5"), ("2 üzeri 10 kaç", "1024"), ("0,1+0,2", "0.3"), ("what is 9 divided by 3?", "3"),
                        ("350'nin yüzde 20'si kaç", "70"), ("20% of 350", "70")):
            assert go(x) == "x:say:" + want, (x, go(x))
        for x, want in (("5 dakika sonra çayı kapat diye hatırlat", "x:timer:300:çayı kapat"), ("yarım saat sonra haber ver", "x:timer:1800:"), ("10 dakikalık zamanlayıcı kur", "x:timer:600:"), ("süt al diye 2 saat sonra hatırlat", "x:timer:7200:süt al"),
                        ("remind me in 5 minutes to call Ali", "x:timer:300:call Ali"), ("set a timer for 30 seconds", "x:timer:30:"), ("zamanlayıcıları iptal et", "x:forget:"),
                        ("not al: 3 ekmek, süt", "x:note:3 ekmek, süt"), ("ekmek al diye not al", "x:note:ekmek al"), ("notlarımı göster", "x:notes:"),
                        ("bilgisayarı kapat", "x:off:60:s"), ("bilgisayarı 30 dakika sonra kapat", "x:off:1800:s"), ("1 saat sonra bilgisayarı yeniden başlat", "x:off:3600:r"), ("shut down the computer in 10 minutes", "x:off:600:s"), ("kapatmayı iptal et", "x:stay:"),
                        ("pencereyi sola yasla", "x:place:left:"), ("discord'u sağa yasla", "x:place:right:discord"), ("pencereyi büyüt", "x:place:max:"), ("karanlık modu aç", "x:dark:"), ("karanlık modu kapat", "x:light:"),
                        ("parlaklığı 50 yap", "x:bright:50"), ("pil yüzde kaç", "x:battery:"), ("diskte ne kadar yer var", "x:disk:"), ("ram ne kadar dolu", "x:ram:"), ("ip adresim ne", "x:ip:"), ("yazı tura at", "x:coin:"), ("zar at", "x:dice:"),
                        ("trendyol'da kulaklık ara", "https://www.trendyol.com/sr?q=kulakl%C4%B1k"), ("hepsiburada'da mouse ara", "https://www.hepsiburada.com/ara?q=mouse")):
            assert go(x) == want, (x, go(x))
        for x in ("24/12/2026", "0532-123-45", "1.250 + 3", "2024-2025", "9**9**9", "1/0", "5 dakika sonra spotify aç", "ram nedir", "kapat", "3 elma", "maximize profits", "steam'i sola yasla", "python ile zamanlayıcı yaz", "bilgisayar neden kapanıyor", "(" * 70 + "1+1"):
            assert not go(x), (x, go(x))
        for x in (y for lang in (0, 1) for y in common.I18N["text"]["cmds"][lang].split("|")):  # Ayarlar'da gösterilen her örnek gerçekten tanınmalı
            if "spotify" not in x and "instagram" not in x and "chrome" not in x:
                assert launch.wanted(x), x
        assert extras.needs_ok("x:off:60:s") and not extras.needs_ok("x:say:shutdown") and not extras.needs_ok("do:mute:")
    finally:
        launch.windows_of = keep
    ring, extras.ring = extras.ring, lambda key: None
    try:
        assert extras.run("x:timer:900:çay")[0] == "x_timer" and "çay" in extras.run("x:list:")[1] and len(extras.timers) == 1
        assert extras.run("x:forget:")[0] == "x_gone" and not extras.timers and extras.run("x:forget:")[0] == "x_none"
    finally:
        extras.ring = ring
    assert "GB" in extras.run("x:disk:")[1] and "GB" in extras.run("x:ram:") and extras.run("x:up:")


def test_anger():
    """Canlandırma normal yüzle başlar ve biter, kafanın penceresinden taşmaz."""
    for level in range(3):
        assert anger.pose(0, level)[0] == 1 and abs(anger.pose(.9999, level)[0] - 1) < .01
        for n in range(200):
            size, dx, _, _ = anger.pose(n / 200, level)
            assert size / 2 + abs(dx) < 1 and all(abs(x) + rad <= 1 and abs(y) + rad <= 1 for x, y, rad, _ in anger.puffs(n / 200, level))
        assert anger.pose(.5, level, calm=True)[1:3] == (0, 0)
    assert all((anger.SKIN / f"{n}.png").exists() for n in ("angry", "rage")) and anger.head(0) is None


def test_outside():
    """Tıklama ve yazı, açılan programın dışındaki pencereye gitmez; e-posta kutusu adres çubuğu sayılmaz."""
    keep, was = tools.screen.items, (launch.owns, launch.to_front)
    web = "Mağaza - Google Chrome"
    try:
        launch.owns, launch.to_front = lambda n, w: w.endswith("Google Chrome"), lambda n, w=0: True
        tools.screen.items = [("text field", "Adres ve arama çubuğu", web, .3, .05), ("text field", "E-posta adresi", web, .3, .5), ("text", "Teslimat adresi", web, .3, .8),
                              ("button", "Ürün, kategori veya marka ara", web, .3, .2), ("button", "Search", "Claude", .3, .4), ("button", "Discord", "taskbar", .3, .99)]
        do = lambda n, tool="click": agent.outside({"name": tool, "args": {"number": n}}, "chrome")
        assert do(5) and do(5, "type_text") and not do(4) and not do(6) and not do(5, "read_file")
        assert tools.address_bar(web)[1].startswith("Adres ve") and tools.search_item(True) == 4
        tools.screen.items = tools.screen.items[1:]
        assert tools.address_bar(web) is None
        launch.to_front = lambda n, w=0: False
        assert agent.outside({"name": "press_keys", "args": {"keys": "a"}}, "chrome")
    finally:
        tools.screen.items = keep
        launch.owns, launch.to_front = was


def test_scan():
    """Ekran okuyucu derleniyor mu? Hata sessizce boş liste verir, ajan da kör kalır."""
    d = desk.Desk()
    try:
        assert isinstance(d._scan(b"").get("items"), list)
    finally:
        d.stop()


def test_other_site():
    """Tarayıcı öndeyken bile ekrandaki sekme istenen site olmayabilir."""
    keep = tools.screen.items
    try:
        for shown, url, answer in (("youtube.com/shorts/a", "https://www.trendyol.com", "youtube.com"), ("trendyol.com/sr?q=a", "https://www.trendyol.com", ""),
                                   ("tr.wikipedia.org/wiki/A", "https://wikipedia.org", ""), ("https://www.google.com/search?q=a", "https://google.com/", "")):
            tools.screen.items = [("text field", f"Adres ve arama çubuğu (contains: {shown})", "A - Google Chrome", .3, .05)]
            assert tools.other_site(url) == answer, (shown, url)
        tools.screen.items = [("text", "a", "Oyun", .3, .05)]
        assert tools.other_site("https://a.com") == ""
    finally:
        tools.screen.items = keep


def test_update():
    import json
    import tempfile
    from pathlib import Path
    import update
    keep = update.ROOT, update.download, dict(update.found)
    root = Path(tempfile.mkdtemp())
    (root / "app").mkdir()
    told = {"version": "1.10.3.5", "sha256": "a" * 64}

    def fetch(url, dest, **k):
        dest = root / "info.json"
        dest.write_text(json.dumps(told))
        return dest
    try:
        update.ROOT, update.download = root, fetch
        for mine, want in ((None, False), ("1.10.3.5", False), ("1.11.0.0", False), ("1.9.300.900", True)):  # None: proje klasörü
            update.found.clear()
            if mine:
                (root / "app" / "build.txt").write_text(mine)
            update.check()
            assert bool(update.found) is want, mine
        told["sha256"] = "bad"
        update.found.clear()
        update.check()
        assert not update.found
    finally:
        update.ROOT, update.download = keep[:2]
        update.found.clear()
        update.found.update(keep[2])


def test_two_currencies():
    import web
    keep = web.money
    try:
        web.money = lambda q, lang: ["rate"]
        assert "rate" in web.search("100 dollars to euros")
    finally:
        web.money = keep


def test_texts():
    import re
    from common import I18N
    for key, row in I18N["text"].items():
        assert len(row) == len(I18N["langs"]) == len(I18N["names"]) == len(I18N["english"]), key
        assert len({tuple(sorted(re.findall(r"{\w}", x))) for x in row}) == 1, key


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
