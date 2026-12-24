<img src="media/banner.png" alt="Evil Agent" width="100%">

# Evil Agent

[English](../README.md) · **Türkçe** · [jeaxtech.org](https://jeaxtech.org/apps/evilagent)

JeaxTech tarafından geliştirildi, jeaxwd tarafından yapıldı.

Bilgisayarında internetsiz çalışan yapay zekâ ajanı. Her bilgisayarda aynı tek model çalışır: Gemma 4 E4B it (Q4_K_M, 5 GB) ve fotoğraf ile ekranı görmesini sağlayan parçası (1 GB). İkisi de Hugging Face'ten iner.

<p align="center"><img src="media/desk.webp" alt="Evil Agent penceresi" width="85%"></p>

## Kurulum

**[EvilAgentSetup.exe dosyasını indir](https://github.com/jeaxwdd/EvilAgent/releases/latest/download/EvilAgentSetup.exe)**

1. `EvilAgentSetup.exe` dosyasına çift tıkla.
2. Dilini seç (10 dil var, varsayılan İngilizce).
3. Açılan pencerede "Uyandır ve kur" düğmesine bas.

Dosyalar `%LOCALAPPDATA%\Evil Agent` klasörüne kurulur. O diskte yer yoksa başka klasör sorar. Windows "Bilgisayarınızı korudu" derse sebebi dosyanın dijital imzası olmamasıdır: "Ek bilgi", sonra "Yine de çalıştır".

Kurulum bitince masaüstünde "Evil Agent" kısayolu olur. Bağlantı koparsa `EvilAgentSetup.exe` dosyasını yeniden çalıştır, kaldığı yerden sürer.

Gerekenler: 64 bit Windows 10 (1809) ya da 11, 8 GB RAM, yaklaşık 15 GB boş disk (NVIDIA kartta 20 GB). 6 GB ve üzeri belleği olan ekran kartı önerilir. Kart yoksa işlemcide çalışır ama yavaştır, özellikle ekran görüntülerinde.

## Neler yapabilir

- Sohbet eder, kod yazar, fotoğrafları anlatır.
- Dosya ve klasör okur (metin, kod, PDF, Word, Excel, resim), arar, yazar, düzenler, PowerShell komutu çalıştırır.
- Ekrana bakar, tıklar, yazar, kaydırır, sürükler.
- Pencereye dosya bırakabilir ya da ekran görüntüsü yapıştırabilirsin (en fazla 25 MB). Kopyası `data/drops` klasöründe durur, sohbetle birlikte silinir.
- Sohbetlerde arama, ad değiştirme, dosya olarak kaydetme, son iletiyi yeniden yanıtlatma, sesli okuma (yalnızca bilgisayardaki seslerle).

Kısayollar: Win+Shift+E pencereyi açar ya da gizler, Ctrl+K arama, Ctrl+J yeni sohbet, boş kutuda yukarı ok son iletini getirir.

Ayarlar (sol altta):

- Genel: program dili, yanıt dili, her sohbette okuduğu kısa not.
- Ekran ve programlar: izin düzeyi, anında komutlar, sitelerin açılacağı tarayıcı.
- Komutlar: anında çalışan örnekler, tıklayınca mesaj kutusuna yazılır.
- Model: belleği bırakma süresi, Heretic.
- Yazı boyutu, verilerin (sohbetleri ve ekran görüntülerini silme), sürüm ve donanım bilgisi.

İzin düzeyleri:

| Düzey | Ne sorar |
|---|---|
| Her seferinde sor | Değişiklik yapan her işi |
| Yalnızca riskli işte sor (varsayılan) | Silme, indirme, sistem ayarı gibi bilinen riskli komutları. Liste her tehlikeyi yakalayamaz |
| Sınırsız erişim | Hiçbir şeyi. Bir sayfadaki ya da dosyadaki yazı modeli yanıltırsa zarar verebilir |

Üzerine yazdığı dosyanın eski hâlini `data/backups` klasörüne koyar.

## Hazır komutlar

Bu istekler modele ve DeskDive'a gitmeden, bir saniyeden kısa sürede yapılır. Program listesi Windows'tan gelir, her bilgisayarda kendi programlarını tanır.

| İş | Örnek |
|---|---|
| Program, oyun, masaüstü simgesi | "spotify aç", "masaüstündeki capcut'u aç", "steam ve discord aç" |
| Program kapatma | "spotify'ı kapat" (kaydedilmemiş iş varsa program sorar) |
| Klasör | "indirilenleri aç", "belgeleri aç", "geri dönüşüm kutusunu aç" |
| Windows ayarı | "bluetooth ayarlarını aç", "wifi ayarlarını aç", "güncellemeleri aç" |
| Site ve arama | "youtube aç", "chrome'da instagram aç", "example.com aç", "google'da hava durumu ara", "youtube'da kedi ara" |
| Site içinde arama | "trendyol'da kulaklık ara", "hepsiburada'da mouse ara" (Amazon, n11, GitHub, Reddit, Pinterest, Bing de olur) |
| Hatırlatıcı | "5 dakika sonra çayı kapat diye hatırlat", "18:30'da toplantı diye hatırlat", "zamanlayıcıları iptal et" |
| Not | "not al: süt", "notlarımı göster" |
| Hesap | "125 çarpı 8 kaç eder", "350'nin yüzde 20'si kaç" |
| Bilgisayar bilgisi | "diskte ne kadar yer var", "ram ne kadar dolu", "pil yüzde kaç", "ip adresim ne" |
| Kapatma (önce onay ister) | "bilgisayarı 30 dakika sonra kapat", "kapatmayı iptal et" |
| Pencere yerleşimi, görünüm | "pencereyi sola yasla", "discord'u sağa yasla", "karanlık modu aç", "parlaklığı 50 yap" (yalnızca dizüstünde) |
| Şans | "yazı tura at", "zar at" |
| Çevirme | "5 mil kaç km", "100 fahrenhayt kaç santigrat", "255 ikilik ne", "2026 roma rakamıyla" |
| Sayılar | "144'ün karekökü kaç", "97 asal mı", "200'e yüzde 25 indirim", "1200 tl 5 kişiye böl" |
| Tarih ve saat | "yılbaşına kaç gün kaldı", "15.05.2030 hangi gün", "tokyo'da saat kaç", "kronometre başlat" |
| Pano ve yazı | "panoda ne var", "panodaki yazıyı büyük harf yap", "kaç kelime: ...", "sesli oku: ..." |
| Seçim | "20 haneli şifre üret", "çay mı kahve mi seç", "kura çek: Ali, Ayşe", "2 takım yap: ..." |
| Bilgisayar | "ekran kartım ne", "en çok ram yiyen programlar", "chrome açık mı", "son indirilen dosyayı göster" |
| Windows | "ekranı kapat", "bilgisayarı uyut", "yeni masaüstü aç", "gizli dosyaları göster", "pencereyi üstte tut" |
| Dosyalar | "ödev adlı dosyayı bul", "büyük dosyaları göster", "aynı dosyaları bul", "son indirilen zip'i çıkar", "indirilenler kaç gb" |
| Yapılacaklar | "yapılacak ekle: ödev", "yapılacaklarımı göster", "yapılacak 1 bitti", "her 30 dakikada bir su iç diye hatırlat", "pomodoro başlat" |
| Bakım | "açılışta başlayan programlar", "en çok işlemci kullanan programlar", "ping kaç", "dns önbelleğini temizle", "geçici dosyalar ne kadar" |
| Görünüm | "görev çubuğunu gizle", "masaüstü simgelerini gizle", "pencereyi saydam yap", "pencereleri dörde böl" |
| Hesap (ek) | "x^2-5x+6=0 çöz", "360 çarpanlarına ayır", "100000 tl 12 ay yüzde 3 faizle taksit", "1250 yazıyla" |
| Önce onay isteyen | "çöp kutusunu boşalt", "oturumu kapat", "indirilenleri düzenle" (geri almak için "düzenlemeyi geri al"), "geçici dosyaları temizle", "görev çubuğunu yeniden başlat" |
| Ses ve müzik | "sesi kıs", "sesi 30 yap", "sesi kapat", "müziği durdur", "sonraki şarkı" |
| Pencere ve sistem | "masaüstüne geç", "pencereleri geri getir", "ekran görüntüsü al", "bilgisayarı kilitle", "saat kaç" |

İki iş "sonra" ile bağlanabilir: "masaüstüne geç sonra capcut'u aç". Açma komutları 10 dilde, ötekiler Türkçe ve İngilizce çalışır. Tanınmayan her cümle modele gider. "Her seferinde sor" düzeyinde bu yol kapalıdır. Hatırlatıcı kuruluysa pencere kapansa da program arkada bekler, bilgisayar kapanırsa hatırlatıcı silinir.

## Hafıza

İlk açılışta program bilgisayarı tarar ve kullanıcıyı tanımaya çalışır: program adları ve kullanım süreleri, klasör adları, dosya türleri, projeler, oyunlar, donanım. Dosyaların içini, tarayıcı geçmişini, şifreleri ve iletileri açmaz. Sonuç yalnızca `data/memory.json` dosyasında durur ve yanıtlarda kullanılır. "Şimdi değil" düğmesi taramayı atlar.

Sohbet kutusuna `/` yazınca komutlar açılır:

| Komut | Ne yapar |
|---|---|
| `/memory` | Bildiklerini listeler |
| `/memory ekle Çayı severim` | Yeni bilgi ekler |
| `/memory sil 3` ya da `/memory sil çay` | Numarasıyla ya da sözcüğüyle siler |
| `/memory tara` | Bilgisayarı yeniden tarar, elle eklenenlere dokunmaz |
| `/memory temizle` | Hepsini siler, önce sorar |

Aynı işler Ayarlar'daki Hafıza sekmesinden de yapılır.

## Masaüstü denetimi (DeskDive)

"DeskDive" demen gerekmez: iş bir programın içinde geçiyorsa ("spotify'da beğenilenleri çal", "ayarlardan bluetooth'u kapat") bu yolu kendisi seçer. Dosya, komut ya da doğrudan adresle biten işlerde fareyi kullanmaz.

Ne zaman kullanılır:

- İş bir pencerenin içindeyse: düğmeye basmak, form doldurmak, menüden seçmek, sürüklemek.
- Ekranı görmek gerekiyorsa: "ekranda ne var", "şu hata ne diyor".
- Sen açıkça istersen: "DeskDive ile...", "fareyle tıkla".

Yapabildikleri:

| Yetenek | Nasıl |
|---|---|
| Ekranı görmek | Ekran görüntüsü alır, gerçek düğme, alan ve yazıları numaralı listeler |
| Tıklamak | Sol, sağ ve çift tıklar. Yeri tahmin etmez, listeden seçer |
| Yazmak | Yazı alanını bulur, tıklar ve yazar |
| Tuşlara basmak | `Ctrl+S`, `Tab`, `Enter`, `Win+D` gibi kısayollar |
| Kaydırmak ve sürüklemek | Liste ya da sayfada kaydırır, bir öğeyi ötekinin üstüne sürükler |
| Açmak | Program, oyun, masaüstü simgesi, klasör, Windows ayarı, istediğin tarayıcıda site |
| Doğru kişiyi bulmak | Mesajı yalnızca adı tam tutan sohbete yazar, bulamazsa sana söyler |

<p align="center"><img src="media/character.webp" alt="Masaüstündeki Evil Agent karakteri" width="85%"></p>

Nasıl çalışır: model işi bir kez adımlara böler. Adı ekranda tek olan adımları program modele yeniden sormadan uygular, kalanlarda model listeden seçer. Adres çubuğuna yazılacak site doğrudan o tarayıcıda açılır, çünkü Enter her seferinde senin onayını ister. Açılan pencere öne gelmezse ya da tarayıcıda başka bir site görünüyorsa kalan adımları uygulamaz.

Kullanılmaz: yukarıdaki hazır komutlar, dosya okuma ve yazma, PowerShell ile yapılabilen işler.

Fare, klavye ve ekran görüntüsü [DeskDive](https://github.com/lymvista/DeskDive) ile çalışır. Model koordinatı güvenilir tahmin edemediği için `app/scan.ps1` ekrandaki düğmeleri ve yazıları gerçek yerleriyle listeler, model numara seçer.

- Çalışırken köşede Evil Agent karakteri görünür ve sohbet penceresi küçülür. Kafasına çift tıklarsan kızar, üst üste yaparsan daha çok öfkelenir.
- Fareye ya da klavyeye dokunursan durur. İki kez Esc de durdurur.
- Enter, silme tuşları ve kapatma kısayolları gibi tuşlarda DeskDive ekranda kendi onayını ister. Bu onay izin düzeyinden bağımsızdır ve programdan kapatılamaz.

Sık kullanılan 200'den fazla programın ve sitenin kısa kılavuzu `app/guides.py` dosyasındadır (Discord, WhatsApp, Spotify, YouTube, Steam, Office, CapCut, OBS, tarayıcılar...): ne nerede durur, kestirmesi ne. İşte adı geçen ya da öndeki programın kılavuzu modele verilir. Windows 10 ve Windows 11 ayrı ayrı anlatılır, kurulu olan kendiliğinden seçilir. Evil hangi Windows'ta olduğunu, Windows'un dilini, ekran sayısını, çözünürlüğü, ölçeği ve varsayılan tarayıcıyı bilir. Sık düğme adları 10 dilde eşleştirilir: "Kaydet" denince ekranda "Speichern" yazsa da bulur. Yeni program eklemek için o dosyaya bir satır yazmak yeter.

Çözünürlük ve ölçek fark etmez: yerler ekranın oranı olarak hesaplanır. Ölçek %100 değilse ilk tıklamadan önce imlecin doğru yere vardığı ölçülür, sapma varsa düzeltilir. Birden çok ekranda model öndeki pencerenin ekranını görür. İş sürerken çözünürlük değişirse eski yerlere tıklanmaz, ekrana yeniden bakılır.

Birden çok iş tek iletide verilebilir ("steam'i aç, sesi 40 yap, sonra discord'da aramayı kapat..."). İstek işlere bölünür, sırayla yapılır, hangisinin yapıldığı "2/6" gibi görünür. Biri olmazsa sonrakine geçilir.

## Web araması

Soru güncel bilgi istiyorsa (haber, hava, döviz, maç, yeni sürüm) Evil kendisi arar ve kaynağını söyler. Hesap, anahtar ve ücret gerekmez. Kaynaklar `app/web.py` dosyasındadır: Vikipedi, haber kuruluşlarının RSS yayınları, GDELT, DuckDuckGo bilgi API'si, Coinbase ve ExchangeRate-API, Open-Meteo. Bunlar bütün interneti aramaz: ürün fiyatı gibi sorularda sonuç çıkmayabilir, o zaman "google'da ... ara" yazılıp tarayıcıda bakılır. Yalnızca aranan sözcükler gönderilir. Ayarlar'dan kapatılabilir.

## Heretic

[Heretic](https://github.com/p-e-w/heretic) modelin gereksiz reddetmelerini azaltır. Sonuç ayrı bir ek dosyadır, asıl model değişmez, Ayarlar'dan açılıp kapanır. Hazır bir ek kurulumla gelir (12 deneme, ret 32/32'den 9/32'ye indi, KL 0,026). Yenisini üretmek için 9 GB belleği olan NVIDIA kart ya da 16 GB RAM gerekir, işlemcide saatler sürer. Repo 28 Kasım 2026'da arşivlendi, bu yüzden son sürüme sabitlendi.

## Klasörler

| Klasör | İçerik |
|---|---|
| `app` | Program kodu |
| `models` | İndirilen modeller |
| `runtime` | Python, llama.cpp, DeskDive, Heretic |
| `data` | Sohbetler, ekran görüntüleri, yedekler, günlükler |

Paylaşırken yalnızca `EvilAgentSetup.exe` yeterli. `app` içinde bir şey değiştirirsen `build/build.ps1` ile yeniden üret. `data` klasörünü paylaşma, sohbetlerin orada.

Kaldırmak için klasörü ve masaüstü kısayolunu sil.

## Güncelleme

jeaxtech.org sitesine yeni sürüm konunca Ayarlar düğmesinin üstünde sarı "Güncelleme hazır" düğmesi çıkar. Tıklayınca program kurulum dosyasını indirir, denetler, kendi dosyalarını yeniler ve yeniden açılır. Sohbetler, hafıza ve model yerinde kalır. Yeni sürüm denetimi günde birkaç kez yapılır.

Yeni sürüm yayınlamak için: `build/build.ps1` ile kurulum dosyasını üret, sonra site klasöründe `npm run yayinla` çalıştır. Sürüm numarası her derlemede kendiliğinden artar. Proje klasöründen çalışan kopya kendini güncellemez, böylece üzerinde çalıştığın kod silinmez.

## Lisanslar

Evil Agent kodu: [MIT](../LICENSE). Gemma 4: Apache 2.0. DeskDive: MIT ya da Apache 2.0. llama.cpp: MIT. Heretic: AGPL-3.0, değiştirilmeden ayrı süreçte çalışır.

## Konuşarak yazma

Yazı kutusundaki mikrofona bas, konuş, yeniden bas: söylediklerin kutuya yazılır, göndermek sana kalır. Sesi modelin kendisi dinler, kayıt bilgisayardan çıkmaz ve saklanmaz. En çok 2 dakika sürer. Tarayıcı penceresi mikrofon iznini ilk kullanımda sorar.
