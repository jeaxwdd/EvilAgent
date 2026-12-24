"""Anında yapılan küçük işler: çeviri, tarih, pano, yazı, seçim, bilgisayar bilgisi, Windows kısayolları.

Yalnızca Python'un ve Windows 10/11'in kendi parçaları: internet, yönetici izni, ek kurulum gerekmez.
match(ileti) -> "ad" + değerler ya da None. run(ad, değerler) -> metin, ("metin anahtarı", değer) ya da None (yapıldı).
"""
import calendar
import ctypes
import datetime as dt
import math
import os
import random
import re
import secrets
import statistics
import string
import subprocess
import threading
import time
import winreg
from ctypes import wintypes
from pathlib import Path

from common import NO_WINDOW

lang = 0  # yanıtın dili, agent.quick_open her iletide ayarlar
LOCALES = ["en-US", "tr-TR", "de-DE", "fr-FR", "es-ES", "it-IT", "pt-BR", "ru-RU", "zh-CN", "ja-JP"]
u32, k32, shell = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.WinDLL("shell32")
P = ctypes.c_void_p
for f, res, args in ((k32.GlobalAlloc, P, [wintypes.UINT, ctypes.c_size_t]), (k32.GlobalLock, P, [P]), (k32.GlobalUnlock, None, [P]), (k32.GlobalFree, P, [P]),
                     (u32.GetClipboardData, P, [wintypes.UINT]), (u32.SetClipboardData, P, [wintypes.UINT, P]), (u32.OpenClipboard, wintypes.BOOL, [P]),
                     (k32.OpenProcess, P, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]), (k32.CloseHandle, None, [P]), (u32.GetWindowLongW, ctypes.c_long, [P, ctypes.c_int])):
    f.restype, f.argtypes = res, args

SKILLS = {}  # {ad: (kalıplar, işlev)}
_DAY = r"(?:\d{1,2}[./-]\d{1,2}[./-]\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2} [a-z]+(?: \d{4})?|[a-z]+ \d{1,2}(?:,? \d{4})?)"
_X = r"\d+(?:[.,]\d+)?"


def skill(name, *patterns):
    """Kalıplar norm() edilmiş iletinin tamamıyla eşleşir: küçük harf, Türkçe harfler sade."""
    def add(fn):
        SKILLS[name] = ([re.compile(rf"(?:(?:bana|lutfen|hadi|hemen|please|can you) )*(?:{p})(?: (?:lutfen|hemen|please|soyle|misin))*[\s.!?]*", re.S) for p in patterns], fn)
        return fn
    return add


def norm(text):
    """Harf harf sadeleştirir. Uzunluk değişmez, böylece bulunan yer asıl metinden kesilebilir."""
    return "".join((c.lower() or c)[0] for c in text.translate(str.maketrans("İIıÖöÜüĞğŞşÇçÂâÎîÛû’‘`", "iiioouuggssccaaiiuu'''")))


def match(text):
    plain = norm(text)
    if len(plain) != len(text):
        return None
    for name, (patterns, _) in SKILLS.items():
        for p in patterns:
            if m := p.fullmatch(plain):
                if name == "is_open" and not known(m[1]):  # "kapı açık mı" bize sorulmuyor
                    return None
                return name, [text[a:b].strip() for a, b in (m.span(i + 1) for i in range(p.groups)) if a >= 0]
    return None


def known(name):
    import launch
    return bool(launch.windows_of(name) or launch.find(name, loose=False))


def run(name, args):
    return SKILLS[name][1](*args)


def num(x):
    return float(x.replace(",", "."))


def show(x):
    return f"{round(x, 6):.10g}" if abs(x) < 1e10 else f"{x:.6g}"


# --- çevirme ---------------------------------------------------------------------

UNITS = [{"km": 1000, "kilometre": 1000, "kilometer": 1000, "m": 1, "metre": 1, "meter": 1, "cm": .01, "santim": .01, "santimetre": .01, "centimeter": .01, "mm": .001, "milimetre": .001,
          "mil": 1609.344, "mile": 1609.344, "inc": .0254, "inch": .0254, "inche": .0254, "ayak": .3048, "feet": .3048, "foot": .3048, "ft": .3048, "yard": .9144, "deniz mili": 1852},
         {"kg": 1000, "kilo": 1000, "kilogram": 1000, "g": 1, "gr": 1, "gram": 1, "ton": 1e6, "mg": .001, "libre": 453.59237, "lb": 453.59237, "pound": 453.59237, "ons": 28.349523125, "oz": 28.349523125, "ounce": 28.349523125},
         {"bayt": 1, "byte": 1, "kb": 1024, "mb": 1024**2, "gb": 1024**3, "tb": 1024**4},
         {"saniye": 1, "second": 1, "sn": 1, "dakika": 60, "dk": 60, "minute": 60, "saat": 3600, "hour": 3600, "gun": 86400, "day": 86400, "hafta": 604800, "week": 604800},
         {"km/h": 1, "kmh": 1, "mph": 1.609344, "m/s": 3.6, "knot": 1.852},
         {"litre": 1, "liter": 1, "lt": 1, "l": 1, "ml": .001, "mililitre": .001, "galon": 3.785411784, "gallon": 3.785411784},
         {"m2": 1, "metrekare": 1, "donum": 1000, "hektar": 10000, "hectare": 10000, "acre": 4046.8564224, "km2": 1e6}]
_U = "|".join(sorted({re.escape(k) for g in UNITS for k in g}, key=len, reverse=True))
_D = r"(?:derece |degrees? )?(?:santigrat|celsius|fahrenhayt|fahrenheit|kelvin|c|f|k)"


@skill("unit", rf"({_X}) ?({_U})s? (?:kac|ne kadar) ({_U})s?(?: (?:eder|yapar|eklenir))?", rf"(?:convert )?({_X}) ?({_U})s? (?:to|in) ({_U})s?")
def unit(x, a, b):
    a, b = norm(a), norm(b)
    for g in UNITS:
        if a in g and b in g:
            return f"{show(num(x) * g[a] / g[b])} {b}"
    raise ValueError("these units do not measure the same thing")


@skill("heat", rf"(-?{_X}) ?({_D}) (?:kac|ne kadar) ({_D})(?: (?:eder|yapar))?", rf"(?:convert )?(-?{_X}) ?({_D}) (?:to|in) ({_D})")
def heat(x, a, b):
    a, b = ("k" if (w := norm(s).split()[-1]).startswith("k") else "f" if w.startswith("f") else "c" for s in (a, b))
    c = {"c": num(x), "f": (num(x) - 32) / 1.8, "k": num(x) - 273.15}[a]
    return f"{show(round({'c': c, 'f': c * 1.8 + 32, 'k': c + 273.15}[b], 2))} " + {"c": "°C", "f": "°F", "k": "K"}[b]


@skill("base", r"(\d{1,18})(?:'?[a-z]{0,3})? (?:sayisi(?:ni|nin)? )?(ikilik|binary|hex|onaltilik|sekizlik|octal)(?: (?:tabanda|sistemde|karsiligi))?(?:'?[a-z]{0,2})?(?: (?:ne|nedir|kac|cevir|yaz))?", r"(\d{1,18}) (?:in|to) (binary|hex|octal)")
def base(n, to):
    return format(int(n), {"i": "b", "b": "b", "h": "X", "s": "o"}.get(norm(to)[0], "X" if norm(to).startswith("onalti") else "o"))


@skill("unbase", r"(?:ikilik |binary )([01]{2,60})(?: (?:sayisi )?(?:kac|nedir|ne|to decimal))?", r"0b([01]{2,60})(?: kac)?")
def unbase(n):
    return str(int(n, 2))


@skill("roman", r"(\d{1,4})(?:'?[a-z]{0,3})? (?:roma rakami(?:yla|ile)?|roman numerals?)(?: (?:ne|nedir|yaz|nasil yazilir))?", r"(\d{1,4}) in roman numerals?")
def roman(n):
    n, out = int(n), ""
    if not 0 < n < 4000:
        raise ValueError("Roman numerals go from 1 to 3999")
    for v, s in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        out, n = out + s * (n // v), n % v
    return out


# --- sayılar ---------------------------------------------------------------------

@skill("root", rf"({_X})(?:'?[a-z]{{0,3}})? (?:karekoku|kare koku)(?: (?:kac|nedir|ne))?", rf"karekok ({_X})", rf"(?:what is the )?square root of ({_X})")
def root(x):
    return show(math.sqrt(num(x)))


@skill("factorial", r"(\d{1,3}) ?(?:faktoriyel|factorial|!)(?:i)?(?: (?:kac|nedir))?", r"factorial of (\d{1,3})")
def factorial(n):
    if int(n) > 170:
        raise ValueError("too large")
    v = math.factorial(int(n))
    return str(v) if v < 10**30 else f"{v:.6e}"


@skill("prime", r"(\d{1,12}) asal(?: sayi)? ?mi", r"is (\d{1,12}) (?:a )?prime(?: number)?")
def prime(n):
    n = int(n)
    return ("x_yes" if n > 1 and all(n % i for i in range(2, math.isqrt(n) + 1)) else "x_no"), ""


@skill("average", rf"({_X}(?:(?: |, ?| ve ){_X})+)(?:'?[a-z]{{0,4}})? (?:ortalamasi|ortalama)(?: (?:kac|nedir|ne))?", rf"(?:the )?average of ({_X}(?:(?: |, ?| and ){_X})+)")
def average(xs):
    parts = re.split(r",\s+|\s+(?:ve|and)\s+|\s+" if " " in xs else ",", norm(xs))  # boşluk yoksa virgül ayraç, varsa ondalık olabilir
    return show(statistics.fmean(map(num, parts)))


@skill("gcd", r"(\d{1,15}) (?:ve|ile) (\d{1,15})(?:'?[a-z]{0,4})? (?:ebob|obeb)(?:'?[a-z]{0,2})?(?: (?:kac|nedir))?", r"gcd of (\d{1,15}) and (\d{1,15})")
def gcd(a, b):
    return str(math.gcd(int(a), int(b)))


@skill("lcm", r"(\d{1,15}) (?:ve|ile) (\d{1,15})(?:'?[a-z]{0,4})? (?:ekok|okek)(?:'?[a-z]{0,2})?(?: (?:kac|nedir))?", r"lcm of (\d{1,15}) and (\d{1,15})")
def lcm(a, b):
    return str(math.lcm(int(a), int(b)))


@skill("raise", rf"({_X})(?: ?(?:tl|lira))?(?:'?[a-z]{{0,3}})? (?:yuzde |%)({_X}) (?:zam|ekle|artir)(?: (?:yap|gelirse|kac olur|kac eder))*")
def more(a, b):
    return show(num(a) * (1 + num(b) / 100))


@skill("add", rf"add ({_X})% to ({_X})")
def add_percent(b, a):
    return more(a, b)


@skill("discount", rf"({_X})(?: ?(?:tl|lira))?(?:'?[a-z]{{0,3}})? (?:yuzde |%)({_X}) indirim(?:li|le)?(?: (?:yap|kac olur|kac eder|kac tl|fiyati))*", rf"({_X}) with ({_X})% (?:off|discount)")
def less(a, b):
    return show(num(a) * (1 - num(b) / 100))


@skill("split", rf"({_X}) ?(?:tl|lira)?(?:'?[a-z]{{0,3}})? (\d{{1,3}}) kisiye bol(?:ustur|unce)?(?: kac(?: tl)? duser)?", rf"split ({_X}) (?:between|by) (\d{{1,3}})(?: people)?")
def split(x, n):
    return show(round(num(x) / int(n), 2))


@skill("bmi", r"(?:boyum |boy )?(\d{3}) ?(?:cm)?,? (?:kilom |kilo )?(\d{2,3}) ?(?:kg|kilo)? (?:vki|vucut kitle (?:indeksi|endeksi)|bmi)(?:m)?(?: (?:kac|nedir))?", r"bmi (\d{3}) ?cm (\d{2,3}) ?kg")
def bmi(h, w):
    return f"{num(w) / (num(h) / 100) ** 2:.1f}"


# --- tarih ve saat ---------------------------------------------------------------

MONTHS = "ocak subat mart nisan mayis haziran temmuz agustos eylul ekim kasim aralik".split(), "january february march april may june july august september october november december".split()


def day(text, future=False):
    """"25 ağustos", "15.05.2011", "may 4 2030" -> tarih. Yıl yoksa bu yıl, future ise sıradaki."""
    s = norm(text)
    if m := re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", s):
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    if m := re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})", s):
        return dt.date(int(m[3]), int(m[2]), int(m[1]))
    parts, today = re.findall(r"[a-z]+|\d+", s), dt.date.today()
    word = next((p for p in parts if p.isalpha()), "")
    month = next((i for names in MONTHS for i, n in enumerate(names, 1) if len(word) > 2 and word.startswith(n)), 0)
    n = [int(p) for p in parts if p.isdigit()]
    if not month or not n:
        raise ValueError("not a date")
    d = dt.date(n[1] if len(n) > 1 else today.year, month, n[0])
    return d if len(n) > 1 or not future or d >= today else d.replace(year=d.year + 1)


def written(d):
    """Tarihin yanıt dilindeki yazılışı, adları Windows verir."""
    st, out = (wintypes.WORD * 8)(d.year, d.month, 0, d.day), ctypes.create_unicode_buffer(100)
    k32.GetDateFormatEx(LOCALES[lang], 0, ctypes.byref(st), "d MMMM yyyy, dddd", out, 100, None)
    return out.value or d.isoformat()


@skill("until", rf"(yilbasi|yeni yil|{_DAY})(?:'?[a-z]{{0,3}})? (?:kac gun (?:kaldi|var)|ne kadar (?:kaldi|var))", rf"how many days (?:until|till|to) (new year|christmas|{_DAY})", rf"days until (new year|christmas|{_DAY})")
def until(text):
    s, today = norm(text), dt.date.today()
    d = dt.date(today.year + 1, 1, 1) if s.startswith(("yil", "yeni", "new")) else day("25 december" if s == "christmas" else text, True)
    return "x_days", str((d - today).days)


@skill("between", rf"({_DAY}) (?:ile|ve) ({_DAY}) arasi(?:nda)?(?: kac gun(?: var)?)?", rf"days between ({_DAY}) and ({_DAY})")
def between(a, b):
    return "x_days", str(abs((day(b) - day(a)).days))


@skill("later", r"(\d{1,5}) (gun|hafta) sonra(?:si)? (?:hangi gun|ayin kaci|hangi tarih|ne gun|tarih ne)", r"(?:what (?:day|date) is (?:it )?)?(\d{1,5}) (day|week)s from (?:now|today)")
def later(n, w):
    return written(dt.date.today() + dt.timedelta(days=int(n) * (7 if norm(w)[0] in "hw" else 1)))


@skill("earlier", r"(\d{1,5}) (gun|hafta) once(?:si)? (?:hangi gundu|ayin kaciydi|hangi tarihti|hangi gun|tarih neydi)", r"(?:what (?:day|date) was (?:it )?)?(\d{1,5}) (day|week)s ago")
def earlier(n, w):
    return written(dt.date.today() - dt.timedelta(days=int(n) * (7 if norm(w)[0] in "hw" else 1)))


@skill("tomorrow", r"yarin (?:gunlerden ne|ayin kaci|hangi gun|tarih ne)", r"what (?:day|date) is (?:it )?tomorrow")
def tomorrow():
    return written(dt.date.today() + dt.timedelta(days=1))


@skill("weekday", rf"({_DAY}) (?:hangi gun(?:du|e denk geliyor|e geliyor)?|gunlerden ne(?:ydi)?)", rf"what day (?:is|was) ({_DAY})")
def weekday(text):
    return written(day(text))


@skill("age", rf"({_DAY})(?: dogumlu(?:yum)?| dogumlu biri|'?[a-z]{{0,3}} dogdum),? kac yasinda(?:yim)?", rf"(?:i was )?born (?:on )?({_DAY}),? how old am i")
def age(text):
    b, now = day(text), dt.date.today()
    if b > now:
        raise ValueError("this date is in the future")
    return str(now.year - b.year - ((now.month, now.day) < (b.month, b.day)))


@skill("week", r"(?:yilin )?kacinci haftada(?:yiz)?|(?:bu hafta )?yilin kacinci haftasi(?:ndayiz)?", r"what week (?:number )?(?:is it|of the year is it)|week number")
def week():
    return str(dt.date.today().isocalendar()[1])


@skill("leap", r"(\d{4}) artik yil ?mi", r"is (\d{4}) a leap year")
def leap(y):
    return ("x_yes" if calendar.isleap(int(y)) else "x_no"), ""


@skill("month", r"(?:bu ayin )?takvim(?:i|ini)? ?(?:goster|ne)?|takvim", r"(?:show (?:me )?)?(?:the |this month s |this month's )?calendar")
def month():
    now, rows = dt.date.today(), []
    for w in calendar.monthcalendar(now.year, now.month):
        rows.append(" ".join(f"{'[' if d == now.day else ' '}{d or '':>2}{']' if d == now.day else ' '}" for d in w))
    return written(now) + "\n```text\n" + "\n".join(rows) + "\n```"


ZONES = {"Turkey Standard Time": "istanbul|ankara|izmir|turkiye|turkey", "GMT Standard Time": "londra|london|ingiltere|england|uk|lizbon|lisbon", "Romance Standard Time": "paris|fransa|france|madrid|ispanya|spain|bruksel|brussels",
         "W. Europe Standard Time": "berlin|almanya|germany|roma|rome|italya|italy|amsterdam|hollanda|netherlands|viyana|vienna|isvicre|stockholm", "Eastern Standard Time": "new york|newyork|washington|toronto|miami|boston",
         "Central Standard Time": "chicago|sikago|houston|dallas", "Pacific Standard Time": "los angeles|san francisco|seattle|las vegas|kaliforniya|california", "Tokyo Standard Time": "tokyo|japonya|japan|osaka",
         "China Standard Time": "pekin|beijing|cin|china|sanghay|shanghai|hong kong", "Korea Standard Time": "seul|seoul|kore|korea|guney kore", "Russian Standard Time": "moskova|moscow", "Arabian Standard Time": "dubai|abu dabi",
         "Azerbaijan Standard Time": "baku|azerbaycan|azerbaijan", "India Standard Time": "delhi|hindistan|india|mumbai", "AUS Eastern Standard Time": "sidney|sydney|melbourne", "Egypt Standard Time": "kahire|cairo|misir|egypt",
         "E. South America Standard Time": "sao paulo|brezilya|brazil", "Singapore Standard Time": "singapur|singapore", "GTB Standard Time": "atina|athens|yunanistan|greece"}
_CITY = "|".join(sorted("|".join(ZONES.values()).split("|"), key=len, reverse=True))


@skill("clock", rf"({_CITY})(?:'?[a-z]{{0,3}})? (?:su an )?saat kac(?: su an)?", rf"what time is it in ({_CITY})(?: now)?", rf"time in ({_CITY})")
def clock(city):
    zone = next(z for z, names in ZONES.items() if norm(city) in names.split("|"))
    raw, i = ctypes.create_string_buffer(432), 0  # DYNAMIC_TIME_ZONE_INFORMATION; yaz saatini Windows hesaplar
    adv = ctypes.WinDLL("advapi32")
    while adv.EnumDynamicTimeZoneInformation(i, raw) == 0:
        if raw.raw[172:428].decode("utf-16-le", "replace").split("\0")[0] == zone:
            utc, there = (wintypes.WORD * 8)(), (wintypes.WORD * 8)()
            k32.GetSystemTime(ctypes.byref(utc))
            if k32.SystemTimeToTzSpecificLocalTimeEx(raw, ctypes.byref(utc), ctypes.byref(there)):
                return f"{there[4]:02}:{there[5]:02}  ({there[3]:02}.{there[1]:02})"
        i += 1
    raise ValueError("Windows does not know this time zone")


_start = [0.0]


@skill("watch", r"kronometre(?:yi)? (?:baslat|ac|kur)", r"start (?:a |the )?stopwatch")
def watch():
    _start[0] = time.monotonic()


@skill("lap", r"kronometre(?:yi)? (?:durdur|kapat|bitir|kac|goster)|kronometre kac(?: oldu)?", r"(?:stop|check) (?:the )?stopwatch")
def lap():
    if not _start[0]:
        return "x_none", ""
    s = int(time.monotonic() - _start[0])
    return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}"


# --- pano ve yazı ------------------------------------------------------------------

def clip(text=None):
    """Panodaki yazı; text verilirse panoya yazar."""
    for _ in range(10):  # başka program panoyu kısa süre tutabilir
        if u32.OpenClipboard(None):
            break
        time.sleep(0.03)
    else:
        raise ValueError("another program is using the clipboard")
    try:
        if text is None:
            h = u32.GetClipboardData(13)
            p = k32.GlobalLock(h) if h else None
            try:
                return ctypes.wstring_at(p) if p else ""
            finally:
                if p:
                    k32.GlobalUnlock(h)
        u32.EmptyClipboard()
        if text:
            data = text.encode("utf-16-le", "surrogatepass") + b"\0\0"
            h = k32.GlobalAlloc(2, len(data))
            ctypes.memmove(k32.GlobalLock(h), data, len(data))
            k32.GlobalUnlock(h)
            if not u32.SetClipboardData(13, h):
                k32.GlobalFree(h)
                raise ValueError("the clipboard could not be written")
        return text
    finally:
        u32.CloseClipboard()


def upper(s):
    return (s.replace("i", "İ") if lang == 1 else s).upper()


def lower(s):
    return (s.replace("I", "ı").replace("İ", "i") if lang == 1 else s).lower()


def changed(fn):
    """Panodaki yazıyı değiştirip geri koyar, ne olduğunu gösterir."""
    was = clip()
    if not was.strip():
        return "x_noclip", ""
    now = fn(was)
    clip(now)
    return "x_copied", now[:500]


_CLIP = r"(?:panodaki|kopyaladigim)(?: (?:yaziyi|metni|yazinin|metnin|yazi|metin))?"


@skill("clip", r"pano(?:yu|da)? (?:goster|oku|ne var|ne yaziyor)|panodakini goster|ne kopyaladim", r"(?:show|read) (?:my |the )?clipboard|what(?:'s| is) (?:in|on) (?:my |the )?clipboard")
def show_clip():
    return clip()[:1500].strip() or ("x_noclip", "")


@skill("clip_clear", r"panoyu (?:temizle|bosalt|sil)", r"(?:clear|empty) (?:my |the )?clipboard")
def clip_clear():
    clip("")


@skill("clip_upper", rf"{_CLIP} (?:buyuk harf(?:e|le)?) ?(?:yap|cevir|yaz)", r"(?:make |convert )?(?:the )?clipboard (?:to )?uppercase")
def clip_upper():
    return changed(upper)


@skill("clip_lower", rf"{_CLIP} (?:kucuk harf(?:e|le)?) ?(?:yap|cevir|yaz)", r"(?:make |convert )?(?:the )?clipboard (?:to )?lowercase")
def clip_lower():
    return changed(lower)


@skill("clip_sort", r"(?:panodaki|kopyaladigim) (?:satirlari|listeyi) (?:sirala|alfabetik sirala|diz)", r"sort (?:the )?clipboard(?: lines)?")
def clip_sort():
    return changed(lambda s: "\n".join(sorted(s.splitlines(), key=norm)))


@skill("clip_unique", r"(?:panodaki|kopyaladigim) (?:tekrar eden|tekrarlanan|ayni) satirlari (?:sil|kaldir|temizle)", r"remove duplicate lines from (?:the )?clipboard")
def clip_unique():
    return changed(lambda s: "\n".join(dict.fromkeys(s.splitlines())))


@skill("clip_tidy", rf"{_CLIP} (?:tek satir|tek satira|duzelt|bosluklarini temizle)(?: (?:yap|cevir|indir))?", r"(?:clean|tidy)(?: up)? (?:the )?clipboard text")
def clip_tidy():
    return changed(lambda s: " ".join(s.split()))


@skill("clip_count", rf"{_CLIP} (?:kac kelime|kac harf|kac karakter|kelimeleri say|kelime sayisi)", r"count (?:the )?(?:words|characters) in (?:my |the )?clipboard")
def clip_count():
    s = clip()
    return "x_count", f"{len(s.split())} / {len(s)}"


@skill("clip_open", r"(?:panodaki|kopyaladigim) (?:linki|adresi|baglantiyi|siteyi) ac", r"open (?:the )?(?:copied link|link in (?:my |the )?clipboard|clipboard link)")
def clip_open():
    import launch
    s = clip().strip()
    if not re.fullmatch(r"https?://[^\s\"]+", s):
        return "x_noclip", ""
    launch.browse(s)


@skill("clip_note", r"(?:panodakini|kopyaladigimi|panodaki yaziyi) not (?:al|et)", r"save (?:the )?clipboard (?:as|to) (?:a )?notes?")
def clip_note():
    import extras
    s = " ".join(clip().split())
    return extras.run("x:note:" + s) if s else ("x_noclip", "")


@skill("copy", r"(?:sunu |bunu )?(?:panoya )?kopyala ?: ?(.+)", r"copy(?: this)? ?: ?(.+)")
def copy(text):
    clip(text)
    return "x_copied", text


@skill("upper", r"(?:sunu |bunu )?buyuk harf(?:le|e)?(?: yaz| cevir| yap)? ?: ?(.+)", r"uppercase ?: ?(.+)")
def say_upper(text):
    return upper(text)


@skill("lower", r"(?:sunu |bunu )?kucuk harf(?:le|e)?(?: yaz| cevir| yap)? ?: ?(.+)", r"lowercase ?: ?(.+)")
def say_lower(text):
    return lower(text)


@skill("reverse", r"(?:sunu |bunu )?ters(?:ten|ine)?(?: yaz| cevir)? ?: ?(.+)", r"([^\s:]+) (?:kelimesini )?tersten yaz", r"reverse ?: ?(.+)")
def reverse(text):
    return text[::-1]


@skill("count", r"kac (?:kelime|harf|karakter) ?: ?(.+)", r"([^\s:]+) kelimesi kac harf(?:li)?", r"(?:count (?:words|letters)|word count) ?: ?(.+)")
def count(text):
    return "x_count", f"{len(text.split())} / {len(text)}"


MORSE = dict(zip("abcdefghijklmnopqrstuvwxyz0123456789", ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----.".split(), strict=True))


@skill("morse", r"(?:mors|morse)(?: alfabesi(?:yle)?| kodu(?:yla)?)?(?: yaz| cevir)? ?: ?(.+)", r"([^\s:]+) mors(?: alfabesi(?:yle|nde)?| kodu(?:yla)?)?(?: (?:yaz|nasil yazilir|nedir))?", r"morse code (?:for |of )(.+)")
def morse(text):
    return "`" + " / ".join(" ".join(MORSE[c] for c in w if c in MORSE) for w in norm(text).split()) + "`"


@skill("speak", r"(?:sunu |bunu )?sesli (?:oku|soyle) ?: ?(.+)", r"(?:say|read) (?:out loud|aloud) ?: ?(.+)")
def speak(text):
    script = ("Add-Type -AssemblyName System.Speech; $s=New-Object Speech.Synthesis.SpeechSynthesizer; "
              "try { $s.SelectVoiceByHints(0,0,0,[Globalization.CultureInfo]$env:EA_LANG) } catch {}; $s.Speak($env:EA_SAY)")
    subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", script], creationflags=NO_WINDOW, env={**os.environ, "EA_SAY": text[:600], "EA_LANG": LOCALES[lang]})


# --- seçim ve şans -----------------------------------------------------------------

@skill("password", r"(?:(\d{1,2}) (?:haneli|karakterli) )?(?:guclu |rastgele |guvenli )?(?:bir )?(?:sifre|parola) (?:uret|olustur|yap|ver)", r"(?:generate|create|make) (?:a )?(?:(\d{1,2})[ -](?:character|digit) )?(?:strong |random )?password")
def password(n="16"):
    n, marks = min(64, max(8, int(n))), "!@#$%&*?-_"
    must = [secrets.choice(s) for s in (string.ascii_lowercase, string.ascii_uppercase, string.digits, marks)]
    out = must + [secrets.choice(string.ascii_letters + string.digits + marks) for _ in range(n - 4)]
    secrets.SystemRandom().shuffle(out)
    return "`" + "".join(out) + "`"


@skill("random", r"(\d{1,9}) ?(?:ile|ve|-|den|dan) ?(\d{1,9})(?: arasi(?:nda|ndan)?)?(?: (?:rastgele|bir))* (?:sayi (?:sec|tut|soyle|ver|uret)|sayi)", r"(?:pick a )?random number (?:between |from )?(\d{1,9}) (?:and|to) (\d{1,9})", r"rastgele (?:bir )?sayi(?: (?:sec|tut|soyle|ver|uret))?")
def rand(a="1", b="100"):
    a, b = sorted((int(a), int(b)))
    return str(random.randint(a, b))


@skill("choose", r"(.+?) m[iu],? (.+?) m[iu](?:,? (.+?) m[iu])? ?,? (?:sen )?(?:sec|birini sec|karar ver)", r"(?:choose|pick|decide)(?: between)? (.+?) or (.+)")
def choose(*options):
    return random.choice(options)


def names(text):
    out = [x.strip() for x in re.split(r"\s*(?:[,;\n]|\s(?:ve|and)\s)\s*", text) if x.strip()]
    if len(out) < 2:
        raise ValueError("at least two names are needed")
    return out


@skill("draw", r"(?:kura cek|birini sec|cekilis yap|sunlardan birini sec) ?: ?(.+)", r"(?:pick one|draw(?: a name)?) ?: ?(.+)")
def draw(text):
    return random.choice(names(text))


@skill("teams", r"(?:(\d{1,2}) )?takim(?:a)? (?:yap|kur|olustur|ayir) ?: ?(.+)", r"(?:make |split into )?(\d{1,2}) teams ?: ?(.+)")
def teams(*a):
    n, people = int(a[0]) if len(a) > 1 else 2, names(a[-1])
    if not 1 < n <= len(people):
        raise ValueError("not enough names for these teams")
    random.shuffle(people)
    return "\n".join(f"{i + 1}. {', '.join(people[i::n])}" for i in range(n))


@skill("shuffle", r"(?:listeyi |sunlari |sunu )?(?:karistir|rastgele sirala) ?: ?(.+)", r"shuffle ?: ?(.+)")
def shuffle(text):
    people = names(text)
    random.shuffle(people)
    return ", ".join(people)


@skill("dices", r"([2-9]|10) (?:tane )?zar at|(?:cift zar|iki zar) at", r"roll ([2-9]|10) dice")
def dices(n="2"):
    out = [random.randint(1, 6) for _ in range(int(n))]
    return f"{' + '.join(map(str, out))} = {sum(out)}"


@skill("rps", r"tas,? kagit,? makas(?: oynayalim)?(?: ?[:,]? ?(tas|kagit|makas))?", r"rock,? paper,? scissors(?: ?[:,]? ?(rock|paper|scissors))?")
def rps(mine=""):
    w = ["🪨", "📄", "✂️"]
    if not mine:
        return random.choice(w)
    me = {"t": 0, "r": 0, "k": 1, "p": 1, "m": 2, "s": 2}[norm(mine)[0]]
    ai = random.randrange(3)
    return ("x_draw", "x_youwin", "x_iwin")[(me - ai) % 3], f"{w[me]} - {w[ai]}"


@skill("color", r"rastgele (?:bir )?renk(?: (?:ver|sec|uret|soyle))?", r"random colou?r")
def color():
    r, g, b = (random.randrange(256) for _ in range(3))
    return f"#{r:02X}{g:02X}{b:02X}  rgb({r}, {g}, {b})"


@skill("rgb", r"#([0-9a-f]{6}) (?:rgb|kac rgb|hangi renk|rgb karsiligi)(?: (?:ne|nedir))?", r"#([0-9a-f]{6}) (?:to|in) rgb")
def rgb(h):
    return f"rgb({', '.join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))})"


# --- bilgisayar bilgisi --------------------------------------------------------------

def reg(path, name, root=winreg.HKEY_LOCAL_MACHINE):
    try:
        with winreg.OpenKey(root, path) as k:
            return str(winreg.QueryValueEx(k, name)[0]).strip()
    except OSError:
        return ""


@skill("windows", r"windows (?:surum(?:u|um)?|versiyon(?:u|um)?)(?: (?:ne|nedir|kac))?|hangi windows (?:var|surumu|kullaniyorum)", r"(?:what |which )?windows version(?: do i have)?")
def win():
    b, k = __import__("sys").getwindowsversion().build, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    return " ".join(f"Windows {11 if b >= 22000 else 10} {reg(k, 'DisplayVersion') or reg(k, 'ReleaseId')} ({b})".split())


@skill("cpu", r"islemcim(?: (?:ne|nedir|hangisi|modeli))", r"(?:what(?:'s| is) my |which )(?:cpu|processor)(?: do i have)?")
def cpu():
    return f"{reg(r'HARDWARE\DESCRIPTION\System\CentralProcessor\0', 'ProcessorNameString')} ({os.cpu_count()})"


@skill("gpu", r"ekran kartim(?: (?:ne|nedir|hangisi|modeli))", r"(?:what(?:'s| is) my |which )(?:gpu|graphics card)(?: do i have)?")
def gpu():
    return ", ".join(dict.fromkeys(x[1] for x in displays())) or ("x_none", "")


def displays():
    """[(aygıt, kart adı)]: görüntü veren ekranlar."""
    out, i, raw = [], 0, ctypes.create_string_buffer(840)
    while True:
        ctypes.memmove(raw, (840).to_bytes(4, "little"), 4)
        if not u32.EnumDisplayDevicesW(None, i, raw, 0):
            return out
        cut = lambda a, b: raw.raw[a:b].decode("utf-16-le", "replace").split("\0")[0]
        if int.from_bytes(raw.raw[324:328], "little") & 1:
            out.append((cut(4, 68), cut(68, 324)))
        i += 1


@skill("screen", r"ekran(?:im|in)? (?:cozunurlugu|cozunurlugum|kac hz|kac hertz|boyutu)(?: (?:ne|nedir|kac))?|cozunurluk (?:ne|kac)|kac hz(?: ekranim)?", r"(?:what(?:'s| is) my )?screen (?:resolution|refresh rate)")
def screen():
    out = []
    for name, _ in displays():
        m = ctypes.create_string_buffer(220)
        ctypes.memmove(ctypes.addressof(m) + 68, (220).to_bytes(2, "little"), 2)
        if u32.EnumDisplaySettingsW(name, -1, m):
            w, h, hz = (int.from_bytes(m.raw[a:a + 4], "little") for a in (172, 176, 184))
            out.append(f"{w} x {h}, {hz} Hz")
    return "\n".join(out) or ("x_none", "")


@skill("name", r"(?:bilgisayar(?:imin|in)?|pc(?:nin|min)?) (?:adi|ismi)(?: (?:ne|nedir))?", r"(?:what(?:'s| is) (?:my |the ))?(?:computer|pc) name")
def name():
    return os.environ.get("COMPUTERNAME", "")


@skill("load", r"(?:islemci|cpu) (?:kullanimi|yuzde kac|kullanimi kac|yuku)(?: (?:ne|kac|nedir))?", r"cpu (?:usage|load)")
def load():
    def read():
        t = [ctypes.c_ulonglong() for _ in range(3)]
        k32.GetSystemTimes(*map(ctypes.byref, t))
        return t[0].value, t[1].value + t[2].value
    a = read()
    time.sleep(0.4)
    b = read()
    return f"CPU: {100 * (1 - (b[0] - a[0]) / max(1, b[1] - a[1])):.0f}%"


@skill("hogs", r"(?:en cok|cok) (?:ram|bellek) (?:yiyen|kullanan|harcayan)(?: (?:ne|programlar|program|uygulamalar))?|ram(?:i|imi) (?:ne|kim) (?:yiyor|kullaniyor)", r"(?:what(?:'s| is) using (?:my )?(?:ram|memory)|top memory (?:apps|programs))")
def hogs():
    ids, got, used = (wintypes.DWORD * 4096)(), wintypes.DWORD(), {}
    k32.K32EnumProcesses(ids, ctypes.sizeof(ids), ctypes.byref(got))
    for pid in ids[:got.value // 4]:
        if not (h := k32.OpenProcess(0x1000, False, pid)):
            continue
        path, n, m = ctypes.create_unicode_buffer(520), wintypes.DWORD(520), (ctypes.c_size_t * 10)()
        if k32.QueryFullProcessImageNameW(P(h), 0, path, ctypes.byref(n)) and k32.K32GetProcessMemoryInfo(P(h), ctypes.byref(m), ctypes.sizeof(m)):
            stem = Path(path.value).stem
            used[stem] = used.get(stem, 0) + m[2]  # WorkingSetSize
        k32.CloseHandle(h)
    return "\n".join(f"- {s}: {b / 2**20:.0f} MB" for s, b in sorted(used.items(), key=lambda x: -x[1])[:6])


@skill("open_windows", r"(?:hangi pencereler|acik pencereler|hangi programlar) (?:acik|ne|neler|listele|goster)|acik pencereler(?:i)?(?: (?:goster|listele|say))?", r"(?:list |show |what are my )?open windows")
def open_windows():
    import extras
    out = []
    for h in extras.windows():
        b = ctypes.create_unicode_buffer(120)
        u32.GetWindowTextW(P(h), b, 120)
        out.append("- " + b.value)
    return "\n".join(out) or ("x_none", "")


@skill("is_open", r"([^\s'][^']{1,30}?) (?:acik|calisiyor) ?m[iu]", r"is ([\w .+-]{2,30}) (?:open|running)")
def is_open(what):
    import launch
    return ("x_yes" if launch.windows_of(what) else "x_no"), ""


@skill("online", r"internet(?:im|e)? (?:var mi|bagli mi|bagli miyim|calisiyor mu)|internete bagli miyim", r"am i (?:online|connected)(?: to the internet)?|is (?:the |my )?internet working")
def online():
    return ("x_yes" if ctypes.WinDLL("wininet").InternetGetConnectedState(ctypes.byref(wintypes.DWORD()), 0) else "x_no"), ""


def folder(guid):
    """Windows'un bildiği klasör: masaüstü OneDrive'a taşınmış olabilir."""
    import uuid
    out = ctypes.c_wchar_p()
    shell.SHGetKnownFolderPath((ctypes.c_ubyte * 16)(*uuid.UUID(guid).bytes_le), 0, None, ctypes.byref(out))
    return Path(out.value or Path.home())


DESK, LOADS = "B4BFCC3A-DB2C-424C-B029-7FE99A87C641", "374DE290-123F-4565-9164-39C4925E467B"


@skill("how_many", r"(masaustu|indirilenler)(?:nde|mde|de|m)? (?:kac dosya var|kac dosya)", r"how many files (?:are )?(?:on|in) my (desktop|downloads)")
def how_many(where):
    items = [x for x in folder(DESK if norm(where).startswith(("mas", "des")) else LOADS).iterdir() if x.name.lower() != "desktop.ini"]
    files = sum(x.is_file() for x in items)
    return "x_files_n", f"{files} / {len(items) - files}"


@skill("last_download", r"(?:en )?son (?:indirilen|indirdigim)(?: dosya(?:yi)?)?(?: (?:goster|bul|ne|nerede|hangisi))?", r"(?:show |find )?(?:my )?(?:last|latest) download(?:ed file)?")
def last_download():
    files = [x for x in folder(LOADS).iterdir() if x.name.lower() != "desktop.ini" and x.suffix.lower() not in (".crdownload", ".part", ".tmp")]
    if not files:
        return "x_none", ""
    f = max(files, key=lambda x: x.stat().st_ctime)
    subprocess.Popen(f'explorer /select,"{f}"')  # açmaz, gösterir: indirilen dosya program olabilir
    return f.name


@skill("bin_size", r"(?:cop|geri donusum) kutusu(?:nda)? (?:ne kadar|kac dosya|dolu mu|kac gb)(?: var| dolu)?", r"(?:how (?:big|full) is the )?recycle bin(?: size)?")
def bin_size():
    raw = ctypes.create_string_buffer(24)  # SHQUERYRBINFO: boyut, bayt, adet
    ctypes.memmove(raw, (24).to_bytes(4, "little"), 4)
    shell.SHQueryRecycleBinW(None, raw)
    size, n = (int.from_bytes(raw.raw[a:a + 8], "little") for a in (8, 16))
    return "x_bin", f"{n} / {size / 2**20:.0f} MB"


# --- Windows'a iş yaptırma ------------------------------------------------------------

def keys(*codes):
    for c in codes:
        u32.keybd_event(c, 0, 1 if c in (0x5B, 0x25, 0x27, 0x2C) else 0, 0)
    for c in reversed(codes):
        u32.keybd_event(c, 0, 3 if c in (0x5B, 0x25, 0x27, 0x2C) else 2, 0)


@skill("bin_empty", r"(?:cop(?: kutusunu|u)|geri donusum kutusunu) (?:bosalt|temizle|sil)", r"empty (?:the |my )?(?:recycle bin|trash)")
def bin_empty():
    if shell.SHEmptyRecycleBinW(None, None, 7):  # onayı biz aldık; kutu zaten boşsa hata döner
        return "x_none", ""


@skill("sleep", r"(?:bilgisayari|pcyi|pc'yi) (?:uyut|uyku moduna al|uykuya al)", r"(?:put (?:the |my )?(?:computer|pc) to sleep|sleep (?:the |my )?(?:computer|pc))")
def sleep():
    threading.Timer(1.5, lambda: ctypes.WinDLL("powrprof").SetSuspendState(0, 0, 0)).start()  # önce yanıt pencereye ulaşsın


@skill("logoff", r"oturumu kapat|oturumdan cik", r"(?:sign|log) (?:me )?(?:out|off)(?: of windows)?")
def logoff():
    threading.Timer(1.5, lambda: u32.ExitWindowsEx(0, 0)).start()


@skill("screen_off", r"ekrani (?:kapat|karart|sondur)|monitoru kapat", r"turn (?:the |my )?(?:screen|monitor) off|turn off (?:the |my )?(?:screen|monitor)")
def screen_off():
    threading.Timer(1, lambda: u32.PostMessageW(P(0xFFFF), 0x112, 0xF170, 2)).start()


_awake = threading.Event()


@skill("awake", r"(?:ekran|bilgisayar|pc) (?:kapanmasin|uyumasin|acik kalsin|uyanik kalsin)", r"keep (?:the |my )?(?:screen|pc|computer) (?:on|awake)")
def awake():
    if _awake.is_set():
        return
    _awake.set()

    def hold():  # ayar, isteyen iş parçacığı yaşadıkça geçerli
        k32.SetThreadExecutionState(0x80000003)
        while _awake.is_set():
            time.sleep(1)
        k32.SetThreadExecutionState(0x80000000)
    threading.Thread(target=hold, daemon=True).start()


@skill("asleep", r"(?:ekran|bilgisayar|pc) (?:kapanabilir|uyuyabilir)", r"(?:the |my )?(?:screen|pc|computer) (?:can|may) sleep")
def asleep():
    _awake.clear()


@skill("shot", r"(?:tum )?ekran(?:in)? (?:goruntusunu|goruntusu|resmini) (?:kaydet|dosyaya kaydet)", r"save (?:a )?screenshot")
def shot():
    keys(0x5B, 0x2C)  # Win+PrtSc: Windows dosyayı kendi kaydeder
    return "x_shot", ""


@skill("task_view", r"(?:gorev gorunumu(?:nu)?|tum pencereleri|butun pencereleri) (?:ac|goster)", r"(?:open )?task view|show all windows")
def task_view():
    keys(0x5B, 0x09)


@skill("desk_new", r"yeni (?:sanal )?masaustu (?:ac|olustur|ekle)", r"(?:new|add|create a) (?:virtual )?desktop")
def desk_new():
    keys(0x5B, 0x11, 0x44)


@skill("desk_next", r"sonraki (?:sanal )?masaustu(?:ne gec)?", r"next (?:virtual )?desktop")
def desk_next():
    keys(0x5B, 0x11, 0x27)


@skill("desk_back", r"onceki (?:sanal )?masaustu(?:ne gec|ne don)?", r"previous (?:virtual )?desktop")
def desk_back():
    keys(0x5B, 0x11, 0x25)


@skill("desk_close", r"(?:bu )?sanal masaustunu kapat", r"close (?:this |the )?virtual desktop")
def desk_close():
    keys(0x5B, 0x11, 0x73)  # pencereler yandaki masaüstüne geçer, kapanmaz


@skill("emoji", r"emoji(?:ler|leri|(?: paneli)(?:ni)?)? (?:ac|goster)", r"(?:open |show )?emoji (?:panel|picker)")
def emoji():
    keys(0x5B, 0xBE)


@skill("clip_history", r"pano gecmisi(?:ni)? (?:ac|goster)", r"(?:open |show )?clipboard history")
def clip_history():
    keys(0x5B, 0x56)


@skill("notices", r"(?:bildirim(?:ler|leri|(?: merkezi)(?:ni)?)|hizli ayarlar(?:i)?|islem merkezini) (?:ac|goster)", r"(?:open |show )(?:my |the )?(?:notifications|action center|quick settings)")
def notices():
    keys(0x5B, 0x41)


@skill("run_box", r"calistir(?: penceresini| kutusunu)? ac", r"open (?:the )?run (?:box|dialog)")
def run_box():
    keys(0x5B, 0x52)


@skill("start", r"baslat menusunu ac", r"open (?:the )?start menu")
def start():
    keys(0x5B)


def explorer(name, value):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced") as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, value)
    shell.SHChangeNotify(0x8000000, 0x1000, None, None)
    u32.SendMessageTimeoutW(P(0xFFFF), 0x1A, 0, "Environment", 2, 200, None)


@skill("hidden_on", r"gizli (?:dosyalari|klasorleri) goster", r"show hidden files")
def hidden_on():
    explorer("Hidden", 1)


@skill("hidden_off", r"gizli (?:dosyalari|klasorleri) gizle", r"hide hidden files")
def hidden_off():
    explorer("Hidden", 2)


@skill("ext_on", r"(?:dosya )?uzantilari(?:ni)? goster", r"show (?:file )?extensions")
def ext_on():
    explorer("HideFileExt", 0)


@skill("ext_off", r"(?:dosya )?uzantilari(?:ni)? gizle", r"hide (?:file )?extensions")
def ext_off():
    explorer("HideFileExt", 1)


def front():
    import extras
    if not (found := extras.windows()):
        raise ValueError("no window is open")
    return found


def area():
    r = wintypes.RECT()
    u32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
    return r


@skill("pin", r"(?:pencereyi|bu pencereyi) (?:ustte|hep ustte|her zaman ustte|one) (?:tut|sabitle)|pencereyi sabitle", r"(?:pin (?:the |this )?window|keep (?:the |this )?window on top)")
def pin():
    u32.SetWindowPos(P(front()[0]), P(-1), 0, 0, 0, 0, 0x13)


@skill("unpin", r"(?:pencereyi|bu pencereyi) (?:ustte tutma|birak|sabitlemeyi kaldir)|sabitlemeyi kaldir", r"unpin (?:the |this )?window")
def unpin():
    for h in front():
        if u32.GetWindowLongW(h, -20) & 8:
            u32.SetWindowPos(P(h), P(-2), 0, 0, 0, 0, 0x13)


@skill("center", r"pencereyi (?:ortala|ortaya al)", r"center (?:the |this )?window")
def center():
    h, a, r = P(front()[0]), area(), wintypes.RECT()
    u32.ShowWindow(h, 9)
    u32.GetWindowRect(h, ctypes.byref(r))
    u32.SetWindowPos(h, None, (a.left + a.right - r.right + r.left) // 2, max(a.top, (a.top + a.bottom - r.bottom + r.top) // 2), 0, 0, 0x15)


@skill("side", r"(?:pencereleri|iki pencereyi) yan yana (?:koy|diz|getir|yap)", r"(?:put )?windows side by side")
def side():
    found, a = front()[:2], area()
    if len(found) < 2:
        return "x_none", ""
    half = (a.right - a.left) // 2
    for i, h in enumerate(found):
        u32.ShowWindow(P(h), 9)
        u32.SetWindowPos(P(h), None, a.left + half * i, a.top, half, a.bottom - a.top, 0x14)


@skill("mkdir", r"masaustu(?:ne|nde)? (.{1,60}?) (?:adinda|adli|isimli|isminde) (?:bir )?klasor (?:olustur|ac|yap)", r"(?:make|create) a folder (?:called|named) (.{1,60}?) on (?:my |the )?desktop")
def mkdir(what):
    (folder(DESK) / safe_name(what)).mkdir(exist_ok=True)


def safe_name(what):
    what = what.strip(" .\"'")
    if not what or re.search(r'[<>:"/\\|?*\x00-\x1f]', what) or re.fullmatch(r"(?i)con|prn|aux|nul|(?:com|lpt)\d", what):
        raise ValueError("Windows does not allow this name")
    return what


NEEDS_OK = {"bin_empty": "Clear-RecycleBin -Force", "logoff": "shutdown /l"}


def about():
    """Modelin bilmesi gereken bilgisayar bilgisi. Ekranlar her seferinde sorulur: çözünürlük iş arasında değişebilir."""
    import launch
    size = screen()
    scale = u32.GetDpiForSystem() * 100 // 96
    lang = ctypes.create_unicode_buffer(90)
    ctypes.windll.kernel32.GetLocaleInfoW(ctypes.windll.kernel32.GetUserDefaultUILanguage(), 0x1001, lang, 90)  # LOCALE_SENGLISHLANGUAGENAME
    size = size.split("\n") if isinstance(size, str) else []
    return (f"{win()}, Windows and most programs are in {lang.value or 'an unknown language'}. "
            f"{len(size) or 1} screen{'s' if len(size) > 1 else ''}: {'; '.join(size) or 'size unknown'}, scale {scale}%. Default browser: {launch.used_browser() or 'unknown'}.")
