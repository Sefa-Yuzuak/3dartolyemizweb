"""Alt sayfa ureteci.

index.html tek sayfa olarak kalir ve kabuk (head, header, footer) icin
tek dogru kaynak odur. Bu betik o kabugu index.html'den okur, icerigi
degistirip alt sayfalari yazar. Boylece menu ya da footer degistiginde
tek yerde degistirmek yeterli olur: index.html, sonra bu betigi calistir.

Kullanim:  python scripts/sayfa-uret.py

Kural: uydurma bilgi yok. Buradaki her olgu (fiyat, sure, yas araligi,
malzeme, kutu icerigi) ya index.html'de, ya Instagram aciklamalarinda ya da
08.10.2026'da okunan Instagram mesajlarinda (sahibin musteriye verdigi fiyat,
sure ve surec) yaziyor; sahibin ayrica teyit ettikleri: Panora AVM atolyesi
bitti, egitim ve Ankara ici yazici tamiri suruyor, STL getirilirse basiliyor.

Urunler content/urunler.json, etiketler content/etiketler.json'dadir: katalog,
urun ve etiket sayfalari, ana sayfanin one cikanlari,
llms.txt ve nginx'teki eski magaza yonlendirmeleri bu iki dosyadan uretilir.
"""
from __future__ import annotations

import html
import hashlib
import io
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import blog
import gorseller
from urun_icerik import kunye, urun_icerik, urun_kunyesi
from iletisim import wa_link, instagram_dugmesi, baglantilari_hazirla

KOK = Path(__file__).resolve().parent.parent
ALAN = "https://artolyemiz.com"
TEL = "https://wa.me/905441885744?text=Merhaba%2C%20siteniz%20%C3%BCzerinden%20ula%C5%9F%C4%B1yorum"

# --------------------------------------------------------------------- urun verisi
# Urun fiyati sitede YAZILMAZ (sahibin karari, 10.12.2026): her is kisiye ozel,
# musteriye ayri teklif veriliyor; sitedeki rakamlar gercek tekliflerin altinda
# kaliyordu. Yerine TEKLIF notu ve WhatsApp'tan teklif iste dugmesi gosterilir.
TEKLIF = "Kişiye özel ürün olduğu için lütfen fiyat teklifi alınız."


def kendi_fotografi(u: dict, kaynakli: set) -> bool:
    """Ana fotografin atolyenin kendi cekimi oldugu KAYITLA biliniyorsa True.

    Kanit uc yoldan biri: tarihli uretim notu; urunler.json'da "foto": "atolye"
    (foto-ekle.py sahibin kendi fotografindan urun acarken yazar); ya da ana gorsel
    gorsel-secimleri.json'da arsiv kaynagi ve SHA-256'siyla kayitli. Kaydi olmayan
    urun "Gorsel temsilidir" kalir: kanitsiz toplu degisiklik yapilmaz (denetim 15.10.2026, P1/03).
    """
    return bool(u.get("uretim_notu")) or u.get("foto") == "atolye" or u["gorsel"] in kaynakli


def urunleri_oku() -> list:
    urunler = json.load(io.open(KOK / "content" / "urunler.json", encoding="utf-8"))
    secim = json.load(io.open(KOK / "content" / "gorsel-secimleri.json", encoding="utf-8"))
    kaynakli = {f["src"] for f in secim["fotograflar"].values() if f.get("source_sha256")}
    for u in urunler:
        u["kart_gorsel"] = u["gorsel"].replace(".webp", "-sm.webp")
        u["not"] = ("Fotoğraf kendi üretimimizden bir örnektir"
                    if kendi_fotografi(u, kaynakli) else "Görsel temsilidir")
        u["wa"] = wa_link(u["ad"], f"{ALAN}/urun/{u['slug']}/")
        for yol in (u["gorsel"], u["kart_gorsel"]):
            if not (KOK / yol.lstrip("/")).exists():
                raise SystemExit(f"{u['slug']}: gorsel yok {yol}")
    return urunler


URUNLER = urunleri_oku()
URUN = {u["slug"]: u for u in URUNLER}
ETIKETLER = json.load(io.open(KOK / "content" / "etiketler.json", encoding="utf-8"))
ETIKET = {e["slug"]: e for e in ETIKETLER}
for _u in URUNLER:
    for _e in _u["etiketler"]:
        if _e not in ETIKET:
            raise SystemExit(f"{_u['slug']}: bilinmeyen etiket '{_e}' (content/etiketler.json)")


def etiket_urunleri(slug: str) -> list:
    return [u for u in URUNLER if slug in u["etiketler"]]


# --------------------------------------------------------------------- icerik

SUREC = [
    "WhatsApp'tan yazın: ne istediğinizi, fotoğrafı ya da elinizdeki 3D dosyayı gönderin.",
    "Elinizde model yoksa biz modelliyoruz ve modelin videosunu size gönderiyoruz.",
    "Beğenirseniz kapora alıp baskıya geçiyoruz; değişiklik isterseniz bu aşamada yapıyoruz.",
    "Baskı ve elle boyama bitince ürünün videosunu tekrar atıyoruz; kalan tutar ödenince "
    "Ankara içinde elden teslim ediyor ya da kargoya veriyoruz.",
]
SURE = ("Genellikle 3-7 gün içinde hazırlanıp kargoya veriliyor. Elle boyanan işlerde süre "
        "üst sınıra yaklaşıyor; yoğun dönemlerde 10-14 güne çıkabiliyor. Kargo 2-3 gün sürüyor.")
SSS_ODEME = ("Ödeme nasıl yapılıyor, taksit var mı?",
             "Modelin videosunu onayladığınızda kapora alıp baskıya geçiyoruz; kalan tutarı ürün "
             "bitince, videosunu gördükten sonra ödüyorsunuz. Taksit imkânımız yok.")

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
         "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


def sevgililer_takvimi() -> dict:
    """Siradaki 14 Subat ve onerilen son siparis gunleri (Turkiye saati).

    Hesap SURE'den: yogun donemde hazirlik 10-14 gune cikabiliyor, kargo 2-3 gun.
    Kargoyla: 14 + 3 = 17 gun once; Ankara ici elden: 14 gun once. Sayfa her
    uretimde siradaki yila gore yazilir, 14 Subat gecince kendiliginden yil atlar."""
    bugun = datetime.now(timezone(timedelta(hours=3))).date()
    gun = date(bugun.year, 2, 14)
    if bugun > gun:
        gun = date(bugun.year + 1, 2, 14)
    yaz = lambda t: f"{t.day} {AYLAR[t.month - 1]}"  # noqa: E731
    return {"yil": gun.year, "gun": f"{yaz(gun)} {GUNLER[gun.weekday()]}",
            "kargo": yaz(gun - timedelta(days=17)), "elden": yaz(gun - timedelta(days=14))}


SEVGILI = sevgililer_takvimi()
SEVGILI_SON = (f"{SEVGILI['yil']} Sevgililer Günü {SEVGILI['gun']}. Bu dönemde iş yoğunluğu "
               "arttığı için hazırlık süresi 10-14 güne çıkabiliyor, kargo da 2-3 gün sürüyor. "
               f"Kargoyla gönderilecek siparişleri en geç {SEVGILI['kargo']}, Ankara içinde elden "
               f"teslim alacağınız siparişleri en geç {SEVGILI['elden']} tarihine kadar vermenizi "
               "öneriyoruz.")

SAYFALAR = [
    {
        "slug": "ankara-3d-baski",
        "title": "Ankara 3D Baskı | Reçine, PLA, PETG, TPU | 3dartolyemiz",
        "desc": "Ankara'da 3D baskı hizmeti. SLA reçine, PLA, PETG ve TPU baskı, "
                "3D modelleme. Ankara içi elden teslim, Türkiye geneli kargo.",
        "h1": "Ankara'da 3D baskı hizmeti",
        "lead": "Ankara'daki atölyemizde kişiye özel figür, hediyelik, ev dekoru ve maket üretiyoruz. "
                "Elinde hazır model varsa basıyoruz, yoksa modeli sıfırdan tasarlıyoruz.",
        "sema": "Service",
        "sema_ad": "3D baskı hizmeti",
        "bolumler": [
            # Adimlarin her olgusu bu sayfada zaten yazili (lead, teslim bolumu, SSS);
            # muadil olcumu (Craftcloud/Protolabs/T3 Dizayn, 13.09.2026): surec akisi
            # her profesyonel atolye sayfasinda var, bizde yoktu.
            {"h2": "Nasıl çalışır?",
             "liste": SUREC},
            {"h2": "Hangi malzemeyle basıyoruz?",
             "p": ["Malzemeyi işin gereğine göre seçiyoruz. Aynı ürünü her malzemeden basmak mümkün ama "
                   "sonuç aynı olmuyor, o yüzden baştan konuşuyoruz."],
             "kartlar": [
                 ("SLA, yani reçine",
                  "İnce detay isteyen figür ve büstlerde kullanıyoruz. Katman izi neredeyse görünmüyor, "
                  "yüz hatları ve küçük parçalar net çıkıyor."),
                 ("PLA",
                  "Dekor, hediyelik ve maketlerin çoğunda tercih ettiğimiz malzeme. Boyayı iyi tutuyor, "
                  "renk seçeneği geniş."),
                 ("PETG",
                  "Dayanım isteyen parçalarda kullanıyoruz. Darbeye ve sıcağa PLA'dan daha dirençli."),
                 ("TPU",
                  "Esnek olması gereken parçalar için. Bükülüp eski hâline dönmesi gereken yerlerde "
                  "bu malzemeye geçiyoruz."),
             ],
             # Kartlardaki ayni bilgi karar tablosu olarak: "benim isim icin hangisi?"
             "tablo": {
                 "basliklar": ["İhtiyaç", "Önerdiğimiz malzeme"],
                 "satirlar": [
                     ["İnce detay: yüz hatları, küçük parçalar, büst", "SLA reçine"],
                     ["Dekor, hediyelik, maket; boyanacak yüzey", "PLA"],
                     ["Darbeye ve sıcağa dayanım", "PETG"],
                     ["Bükülüp eski hâline dönmesi gereken parça", "TPU"],
                 ]}},
            {"h2": "Ankara içi teslim, Türkiye geneli kargo",
             "p": ["Ankara içindeyseniz ürünü elden teslim edebiliyoruz. Atölyemiz Yenimahalle'de, "
                   "Nazım Hikmet Kültür Merkezi'nin yanında. Türkiye'nin her yerine de güvenli kargo ile "
                   "gönderim yapıyoruz.", SURE]},
            {"h2": "Ankara'da ne bastırabilirsiniz?",
             "liste": [
                 '<a href="/kisiye-ozel-3d-figur/">Kişi, evcil hayvan veya karakter fotoğrafından üretilen kişiye özel figür</a>',
                 '<a href="/3d-baski-maket/">Fotoğraftan modellenen araba ve motosiklet maketi, diorama</a>',
                 "Çerçeve, plaket, lamba ve stand gibi kişiye özel ev dekoru",
                 '<a href="/etiket/toplu-siparis/">Etkinlik ve firma hediyeliği olarak toplu anahtarlık üretimi</a>',
                 '<a href="/etiket/pasta-susu/">Pasta süsü, yaş rakamı ve doğum günü figürleri</a>',
                 '<a href="/stl-dosyasi-bastirma/">Elinizdeki STL ya da 3MF dosyasının baskısı</a>',
                 '<a href="/3d-yazici-egitimi/">3D yazıcı eğitimi</a> ve '
                 '<a href="/3d-yazici-tamiri-ankara/">Ankara içi 3D yazıcı tamiri</a>',
             ]},
            {"h2": "Fiyat",
             "p": [TEKLIF + " Her işi ölçüsüne, detayına ve boyasına göre ayrı fiyatlıyoruz. "
                   "Ürün görselini, fotoğrafı ya da fikrinizi WhatsApp'tan gönderin, size özel "
                   "teklifi hemen verelim."]},
        ],
        "sss": [
            ("Ankara'da elden teslim alabilir miyim?",
             "Evet. Ankara içindeyseniz ürünü elden teslim edebiliyoruz, ayrıntıyı WhatsApp'tan konuşuyoruz."),
            ("Teslimat ne kadar sürer?", SURE),
            ("Şehir dışına gönderim yapıyor musunuz?",
             "Evet, Türkiye'nin her yerine güvenli kargo ile gönderim yapıyoruz."),
            ("Elimde 3D model yok, yine de bastırabilir miyim?",
             "Bastırabilirsiniz. Kendi STL dosyanızı getirirseniz doğrudan basıyoruz; getirmezseniz "
             "fikri, fotoğrafı ya da ölçüyü alıp modeli biz çıkarıyoruz."),
            SSS_ODEME,
        ],
    },
    {
        "slug": "kisiye-ozel-3d-figur",
        "title": "Figür Yaptırma | Fotoğraftan Kişiye Özel 3D Figür | Ankara",
        "desc": "Fotoğraftan kişiye özel 3D figür: kişi, aile, evcil hayvan ve karakter. Elle boyama, "
                "kişiye özel fiyat teklifi. Ankara'da üretim, Türkiye geneli kargo.",
        "h1": "Kişiye özel 3D figür yaptırma",
        "lead": "Bir fotoğraf yeterli. Kişiyi, evcil hayvanı ya da sevdiğiniz karakteri modelleyip "
                "basıyor, elle boyayıp gönderiyoruz.",
        "sema": "Service",
        "sema_ad": "Kişiye özel 3D figür üretimi",
        "bolumler": [
            {"h2": "Ne tür figürler yapıyoruz?",
             "kartlar": [
                 ("Evcil hayvan figürü",
                  "Köpeğinizin ya da kedinizin fotoğrafından, tüy rengine kadar boyanmış figür ya da "
                  'anahtarlık. <a href="/etiket/evcil-hayvan-figuru/">Evcil hayvan çalışmalarımız</a>.'),
                 ("Aile ve kişi figürü",
                  "ARTOPOP aile figürleri ve tek kişilik portre figürler; genelde 15-20 cm. Yıldönümü "
                  "ve doğum günü hediyesi olarak en çok istenenler."),
                 ("Karakter ve oyun figürü",
                  "Anime karakterleri, oyun figürleri ve koleksiyonluk büstler. İnce detay "
                  'gerektiği için genelde reçineyle basıyoruz. <a href="/etiket/karakter-figuru/">'
                  "Karakter figürleri</a>."),
                 ("Diorama ve set",
                  "Kamp ateşi dioraması ya da mini figür setleri gibi, birden çok parçanın "
                  "bir arada durduğu çalışmalar."),
             ]},
            {"h2": "Figür örneklerimiz",
             "p": ["Atölyede ürettiğimiz figürlerden bir seçki. Her birini farklı ölçü, renk ya da "
                   "kişiye özel detayla yeniden yapabiliyoruz."],
             "urun_kartlari": ["kisiye-ozel-artopop-aile-figuru", "kisiye-ozel-kopek-figuru",
                               "kisiye-ozel-kedi-figuru", "pop-tarzi-futbolcu-figuru",
                               "kisiye-ozel-anime-karakter-figuru", "evcil-hayvan-anahtarlik",
                               "artopop-kendin-boya-kutusu", "samuray-bustu-figuru"]},
            {"h2": "Nasıl ilerliyoruz?",
             "liste": SUREC},
        ],
        "sss": [
            ("Fotoğraftan figür yapmak için nasıl bir fotoğraf gerekiyor?",
             "Yüzün ya da vücudun net göründüğü bir fotoğraf yeterli. Birden fazla açı varsa "
             "benzerlik daha yüksek çıkıyor."),
            ("Figürler boyalı mı geliyor?",
             "Evet, figürleri elle boyayıp gönderiyoruz. Kendiniz boyamak isterseniz boyanmamış "
             "hâliyle de hazırlayabiliyoruz."),
            ("Figür yaptırmak ne kadar tutar?",
             "Her figür kişiye özel modellendiği için sabit bir fiyatımız yok. Fiyatı boy, kişi "
             "sayısı, detay ve boya işçiliği belirliyor; boyasız gönderip boyaları kutuya "
             "eklediğimiz seçenek daha uygun. Fotoğrafı WhatsApp'tan gönderin, size özel fiyat "
             "teklifi verelim."),
            ("Figürler kaç santim oluyor?",
             "Kişi figürlerini genelde 15-20 cm yapıyoruz; anahtarlık boyu 5-7 cm. 3 cm gibi çok "
             "küçük ve detaylı işler reçineyle basılıyor, o da maliyeti artırıyor."),
            ("Figür ne kadar sürede hazır olur?", SURE),
            SSS_ODEME,
            ("Anime ya da oyun karakteri figürü yapıyor musunuz?",
             "Evet. Katalogda anime tarzı, chibi tarzı ve oyun karakteri figürleri var. İnce detay "
             "gerektiği için bu figürleri genelde reçineyle basıyoruz."),
        ],
    },
    {
        "slug": "3d-baski-maket",
        "title": "Maket Yaptırma | Araba ve Motosiklet Maketi | Ankara",
        "desc": "Fotoğraftan araba ve motosiklet maketi yaptırma: plakası ve platformuyla, elle "
                "boyanmış. Diorama ve araç standı da yapıyoruz. Ankara'dan Türkiye geneli kargo.",
        "h1": "Araba ve motosiklet maketi yaptırma",
        "lead": "Arabanızın ya da motosikletinizin fotoğrafından maketini modelliyor, basıyor ve "
                "elle boyuyoruz. Sahne kurgulu dioramalar ve isimli masaüstü araç standları da yapıyoruz.",
        "sema": "Service",
        "sema_ad": "3D baskı maket üretimi",
        "bolumler": [
            # Olgular: katalog kartlari ve Instagram mesajlari (08.10.2026): maketler
            # 20 cm, plaka ve platform dahil; mimari maket ve olcekli calisma YOK
            # (sahibin mesajlardaki cevabi: "mimari modeli calismiyorum",
            # "olcekli calismiyoruz, toplam uzunluk 20 santim").
            {"h2": "Ne tür maketler yapıyoruz?",
             "kartlar": [
                 ("Araba maketi",
                  "Aracın fotoğrafından modellenen, plakası ve platformuyla elle boyanmış araba "
                  'maketi. <a href="/etiket/araba-maketi/">Araba maketi örnekleri</a>.'),
                 ("Motosiklet maketi",
                  "El boyaması, gerçekçi detaylı motosiklet maketi; isterseniz sürücü figürüyle. "
                  '<a href="/etiket/motosiklet-maketi/">Motosiklet maketi örnekleri</a>.'),
                 ("Diorama",
                  "Sahne kurgulu, çok parçalı çalışmalar: kamp ateşi dioraması gibi birden çok "
                  "figürün bir sahnede durduğu işler."),
                 ("İsimli araç standı",
                  "İsim yazılı, masaüstünde duran araba figürü standı. Hediye olarak da isteniyor."),
             ]},
            {"h2": "Maket örneklerimiz",
             "urun_kartlari": ["cub-motosiklet-maketi", "renault-megane-araba-maketi",
                               "off-road-arazi-araci-maketi", "naked-motosiklet-maketi",
                               "cupra-araba-maketi-dioramali", "doc-hudson-araba-maketi",
                               "chopper-motosiklet-maketi", "kisiye-ozel-araba-standi"]},
            {"h2": "Nasıl ilerliyoruz?",
             "liste": SUREC},
            {"h2": "Hangi malzemeyle basıyoruz?",
             "p": ['Maketlerin çoğunda PLA kullanıyoruz: boyayı iyi tutuyor, renk seçeneği geniş. '
                   'Malzemeyi yine de işin gereğine göre seçiyoruz; seçenekler '
                   '<a href="/ankara-3d-baski/">Ankara 3D baskı sayfasında</a> yazılı.']},
            {"h2": "Fiyat",
             "p": [TEKLIF + " Her maket aracın kendisinden modellendiği için fiyatı aracın "
                   "detayı, diorama ve yazı istekleri ile boya işçiliği belirliyor. Aracınızın "
                   "fotoğrafını WhatsApp'tan gönderin, size özel teklifi verelim."]},
        ],
        "sss": [
            ("Kendi arabamın maketini yaptırabilir miyim?",
             "Evet. Aracınızın fotoğrafından modeli hazırlıyor, basıyor ve detaylı boyuyoruz. "
             "Önizlemeyi onayladıktan sonra üretime geçiyoruz."),
            ("Araba maketi ne kadar?",
             "Her maket kişiye özel modellendiği için sabit bir fiyatımız yok; fiyatı aracın "
             "detayı, platform ve yazı istekleri ile boya işçiliği belirliyor. Aracınızın "
             "fotoğrafını gönderin, size özel fiyat teklifi verelim."),
            ("Mimari ya da ölçekli maket yapıyor musunuz?",
             "Hayır. Mimari proje maketi yapmıyoruz, ölçekli (1/24, 1/50 gibi) de çalışmıyoruz. "
             "Araba ve motosiklet maketlerini toplam boyu genelde 20 cm olacak şekilde üretiyoruz."),
            ("Maket ne kadar sürede hazır olur?", SURE),
            SSS_ODEME,
            ("Elimde 3D model var, sadece baskı yaptırabilir miyim?",
             "Evet. Hazır modeliniz varsa doğrudan basıyoruz; yoksa modeli biz tasarlıyoruz."),
        ],
    },
    {
        # 12.2026: bir kosu kulubu yoneticisi bu urunu yaptirmak icin Google'da firma
        # bulamadi. Olculdu: "3d harita baski", "kabartma harita yapimi/fiyatlari",
        # "strava 3d print map" araniyor; TR'de siparis alan firma cikmiyor (yalniz
        # yabanci servisler ve ucretsiz uretec araclari). Olgular kulup icin yapilan
        # haritanin fotografindan: kabartma bloklar, yesil parklar, kirmizi rota,
        # kosucu figuru, alt seritte kulup adi ve tarih.
        "slug": "3d-harita-rota-maketi",
        "title": "3D Harita ve Koşu Rotası Maketi | Kabartma Şehir Haritası",
        "desc": "Koşu, bisiklet ya da yürüyüş rotanızı kabartma 3D şehir haritasına çeviriyoruz: "
                "sokaklar, parklar, renkli rota, kulüp adı ve tarih. Türkiye geneli kargo.",
        "h1": "3D harita ve koşu rotası maketi",
        "lead": "Koştuğunuz yerin sokaklarını kabartma olarak basıyor, rotanızı renkli bir çizgiyle "
                "üstüne işliyoruz. Altına kulübünüzün adını ve tarihi yazıyor, isterseniz koşucu "
                "figürünü de haritanın üstüne yerleştiriyoruz.",
        "sema": "Service",
        "sema_ad": "3D kabartma harita ve rota maketi",
        "bolumler": [
            {"h2": "Ne yapıyoruz?",
             "kartlar": [
                 ("Koşu rotası haritası",
                  "İlk koşu, yarış ya da maraton rotası: bina blokları kabartma, parklar yeşil, rota "
                  "kırmızı ve yükseltili. Koşu kulüplerine hatıra ve ödül olarak."),
                 ("Bisiklet ve yürüyüş rotası",
                  "Tur, parkur ya da doğa yürüyüşü rotasını aynı yöntemle haritaya işliyoruz."),
                 ("Anlamlı bir yerin haritası",
                  "Tanıştığınız mahalle, büyüdüğünüz sokak, evlendiğiniz şehir: rota yerine bir "
                  "işaretle gösteriyoruz. Yıldönümü ve "
                  '<a href="/sevgililer-gunu-hediyesi/">Sevgililer Günü hediyesi</a> olarak da güzel.'),
                 ("Kulüp ve kurum hediyesi",
                  'Kulüp adı, etkinlik ve tarihle; aynı haritayı ekibin her üyesi için çoğaltıyoruz. '
                  '<a href="/etiket/toplu-siparis/">Toplu sipariş</a>.'),
             ]},
            # 12.2026 arastirmasi: AI cevaplari ilk elden ornek ve soruyla birebir
            # ortusen paragraf alintiliyor. Olgular urunler.json'daki kayittan
            # (Kavaklidere ilk 5K, logo/ad/mesafe/tarih seridi, kosucu figuru).
            {"h2": "Örnek çalışma: Kavaklıdere 5K haritası",
             "p": ["Bir koşu kulübünün Kavaklıdere'deki ilk 5K koşusu için yaptığımız harita. "
                   "Bina blokları kabartma, parklar yeşil, rota kırmızı ve yükseltili. Alt şeritte "
                   "kulübün logosu, adı, koşunun mesafesi ve tarihi yazıyor; bitmiş hâlinde "
                   "haritanın üstünde koşucu figürü duruyor. Sayfanın üstündeki fotoğraf bitmiş "
                   "haritayı, aşağıdaki kart yazıcıda basılırken hâlini gösteriyor; ikisi de "
                   "atölyemizde çekildi."],
             "urun_kartlari": ["kosu-rotasi-3d-sehir-haritasi"]},
            {"h2": "Hangi koşular için?",
             "liste": ["İlk 5K ya da 10K: koşuya yeni başlayan birine ilk yarışının hatırası.",
                       "Yarı maraton ve maraton: bitirilen yarışın rotası, mesafe ve tarihle.",
                       "Kulüp koşuları ve kurum etkinlikleri: aynı harita her katılımcıya, "
                       "isterseniz her birine kendi adıyla.",
                       "Bisiklet turları ve doğa yürüyüşleri: parkur aynı yöntemle işleniyor."]},
            {"h2": "Ne göndermeniz gerekiyor?",
             "liste": ["Rota: Strava ya da Garmin'den GPX dosyası, rota ekranının görüntüsü ya da "
                       "haritada çizdiğiniz yol.",
                       "Haritaya girecek bölge: rotanın çevresi mi, bütün mahalle mi?",
                       "Yazı: kulübün ya da etkinliğin adı, mesafe ve tarih.",
                       "Logo: kulübün logosu varsa alt şeride koyuyoruz.",
                       "Figür isterseniz koşucunun fotoğrafı; figürü fotoğraftan modelliyoruz.",
                       "Kaç adet olacağı: kulüp üyeleri için çoğaltılacak mı?"]},
            {"h2": "Nasıl ilerliyoruz?", "liste": SUREC},
            {"h2": "Fiyat",
             "p": [TEKLIF + " Fiyatı haritanın boyutu, bölgedeki sokak yoğunluğu, figür ve adet "
                   "belirliyor. Rotanızı WhatsApp'tan gönderin, size özel teklifi verelim."]},
        ],
        "sss": [
            ("Strava rotamdan 3D harita yapılır mı?",
             "Evet. Rotayı Strava ya da Garmin'den GPX dosyası olarak dışa aktarıp ya da rota "
             "ekranının görüntüsünü WhatsApp'tan gönderin; haritaya biz işliyoruz."),
            ("GPX dosyasını nereden alırım?",
             "Strava'da aktiviteyi bilgisayardan açınca menüde GPX olarak dışa aktarma seçeneği "
             "var; Garmin Connect'te de aynı seçenek bulunuyor. Bulamazsanız rota ekranının "
             "görüntüsü de yeterli."),
            ("Maraton bitiren birine ne hediye alınır?",
             "Koştuğu rotanın kabartma 3D haritası: rota renkli bir çizgiyle işleniyor, altına "
             "adı, mesafe ve tarih yazılıyor. İsterseniz fotoğrafından koşucu figürünü de "
             "modelleyip haritanın üstüne yerleştiriyoruz."),
            ("Koşu kulübümüzün her üyesi için yaptırabilir miyiz?",
             "Evet. Aynı haritayı kulüp üyeleri için çoğaltıyoruz; her birine isim de "
             "yazılabiliyor. Adedi yazın, teklifi ona göre verelim."),
            ("Haritanın üstüne figür eklenebilir mi?",
             "Evet. Koşucunun fotoğrafından figürünü modelleyip haritanın üstüne yerleştiriyoruz."),
            ("Yalnız bir yerin haritası olur mu, rota şart mı?",
             "Rota şart değil. Bir mahallenin ya da şehrin haritasını basıp önemli bir noktayı "
             "işaretleyebiliyoruz."),
            ("Ne kadar sürede hazır olur?", SURE),
            SSS_ODEME,
        ],
    },
    {
        "slug": "3d-modelleme",
        "title": "3D Modelleme Hizmeti | Ankara | 3dartolyemiz",
        "desc": "Elinizde model yoksa sıfırdan tasarlıyoruz. Fikir, fotoğraf ya da ölçüden "
                "baskıya hazır 3D model. Ankara'da 3D modelleme hizmeti.",
        "h1": "3D modelleme hizmeti",
        "lead": "Baskı almak için önce bir modele ihtiyaç var. Elinizde yoksa o kısmı biz üstleniyoruz.",
        "sema": "Service",
        "sema_ad": "3D modelleme",
        "bolumler": [
            {"h2": "Ne zaman modelleme gerekir?",
             "p": ["Hazır bir dosyanız varsa doğrudan baskıya geçebiliyoruz. Ama çoğu iş öyle "
                   "başlamıyor. Aklınızda bir fikir, elinizde bir fotoğraf ya da bir ölçü oluyor. "
                   "Modelleme tam olarak bu aradaki adım."],
             "kartlar": [
                 ("Fikirden",
                  "Anlattığınız şeyi çiziyor, ölçülendirip baskıya hazır hâle getiriyoruz."),
                 ("Fotoğraftan",
                  "Kişi, evcil hayvan ya da araç fotoğrafından model çıkarıyoruz. "
                  "Kişiye özel figürlerin çoğu böyle üretiliyor."),
                 ("Ölçüden",
                  "Belirli bir yere oturması gereken parçalarda ölçüyü alıp modeli ona göre kuruyoruz."),
             ]},
            {"h2": "Elinizde dosya varsa",
             "p": ['Modeliniz hazırsa modelleme gerekmez: <a href="/stl-dosyasi-bastirma/">STL ya da '
                   "3MF dosyanızı doğrudan basıyoruz</a>. Dosyanız yoksa modelin videosunu size "
                   "gönderiyor, onayınızdan sonra baskıya geçiyoruz."]},
            {"h2": "Modelleme sonunda ne alıyorsunuz?",
             "p": ["Baskıya hazır bir model ve onun basılmış hâli. Model üzerinde değişiklik "
                   "isterseniz önizleme aşamasında birlikte düzeltiyoruz, üretim onayınızdan sonra "
                   "başlıyor."]},
        ],
        "sss": [
            ("Sadece modelleme yaptırıp baskıyı başka yerde aldırabilir miyim?",
             "Bunu WhatsApp'tan konuşalım, işin kapsamına göre değerlendiriyoruz."),
            ("Modelleme fiyatı nasıl belirleniyor?",
             "İşin karmaşıklığına göre değişiyor. Fikri anlattığınızda net bir teklif veriyoruz."),
        ],
    },
    {
        "slug": "dogum-gunu-boyama-atolyesi",
        "title": "Doğum Günü Boyama Atölyesi | Ankara | 3dartolyemiz",
        "desc": "Çocuk doğum günlerine gelen 3D figür boyama atölyesi. Tüm boya ve figürler dahil, "
                "8-10 kişilik gruplara uygun, ortalama 45 dakika. Ankara.",
        "h1": "Doğum günü boyama atölyesi",
        "lead": "Evinize ya da parti alanınıza geliyoruz. Minik davetliler kendi figürlerini boyuyor "
                "ve boyadıkları figür onlarda kalıyor.",
        "sema": "Service",
        "sema_ad": "Doğum günü boyama atölyesi",
        "bolumler": [
            {"h2": "Atölye nasıl işliyor?",
             "p": ["Kurulumu biz yapıyoruz, siz hiçbir şey hazırlamıyorsunuz. Çocuklar 3D "
                   "yazıcıdan çıkmış boyanmamış figürleri alıyor ve kendi renkleriyle boyuyor. "
                   "Atölye bitince herkes kendi figürüyle evine gidiyor."],
             "kartlar": [
                 ("Tüm malzeme bizden",
                  "Boyalar ve figürler dahil. Ek bir malzeme almanız gerekmiyor."),
                 ("8-10 çocuklu gruplara uygun",
                  "Bu sayıda herkes rahat rahat masaya sığıyor ve ilgilenebiliyoruz."),
                 ("Ortalama 45 dakika",
                  "Doğum günü programını bölmeyecek, çocukların da sıkılmayacağı bir süre."),
                 ("5-12 yaş için ideal",
                  "Farklı yaş gruplarına göre de uyarlayabiliyoruz, önceden konuşmamız yeterli."),
             ]},
            {"h2": "Kendin Boya Seti",
             "p": ["Atölyeye gelemiyorsanız aynı deneyimin kutulu hâli var. Kutunun içinde "
                   "boyanmamış figür, beş renkli mini boya ve iki fırça çıkıyor. Doğum günü "
                   'hediyesi olarak da veriliyor. <a href="/etiket/kendin-boya-seti/">Kendin boya '
                   "setlerimiz</a>."],
             "urun_kartlari": ["kendin-boya-unicorn-seti", "artopop-kendin-boya-kutusu",
                               "toplu-boyama-figuru"]},
            {"h2": "Kafede, okulda, kurumda atölye",
             "p": ["Atölyeyi yalnız doğum günlerinde değil kafelerde, AVM'lerde, okul ve kurum "
                   "etkinliklerinde de yapıyoruz. Daha önce Podium AVM Ancyra Kafe, Grande Oyun Sokağı, "
                   "Ümitköy ve Escape Garden'da atölyeler düzenledik; bir dönem Panora AVM'de hafta "
                   "sonları figür boyama atölyesi yaptık.",
                   "İsterseniz figürleri ve boyaları kutulayıp size gönderiyoruz, etkinliği kendiniz "
                   "yapıyorsunuz; isterseniz birlikte yapıyoruz. Toplu boyama figürünün adet fiyatı "
                   "kişi sayısına göre netleşiyor."]},
        ],
        "sss": [
            ("Doğum günü etkinliği hangi yaş grubuna uygun?",
             "Boyama atölyemiz genellikle 5-12 yaş arası çocuklar için idealdir, farklı yaş "
             "gruplarına göre de uyarlayabiliyoruz."),
            ("Etkinlik ne kadar sürüyor?",
             "Ortalama 45 dakika sürüyor. Grup kalabalıksa biraz uzayabiliyor."),
            ("Boya ve figürleri biz mi temin ediyoruz?",
             "Hayır, tüm boya ve figürler bize ait. Siz sadece yeri ayarlıyorsunuz."),
            ("Etkinlik için nasıl yer ayırtabilirim?",
             "WhatsApp üzerinden tarih ve kişi sayısını yazmanız yeterli, uygunluğu birlikte netleştiriyoruz."),
        ],
    },
]

SAYFALAR += [
    {
        "slug": "stl-dosyasi-bastirma",
        "title": "STL Dosyası Bastırma | Ankara 3D Baskı Hizmeti | 3dartolyemiz",
        "desc": "Elinizdeki STL, 3MF ya da OBJ dosyasını Ankara'da basıyoruz; dosyanız yoksa modeli "
                "biz çıkarıyoruz. Dosyayı görüp fiyat teklifi veriyoruz. Türkiye geneli kargo.",
        "h1": "STL dosyası bastırma",
        "lead": "Kendi 3D dosyanızı getirirseniz doğrudan basıyoruz. Getirmezseniz sorun değil: "
                "fotoğraftan ya da fikirden modeli biz çıkarıyoruz.",
        "sema": "Service",
        "sema_ad": "STL dosyasından 3D baskı",
        "bolumler": [
            {"h2": "Dosyanız varsa",
             "p": ["STL, 3MF ya da OBJ dosyanızı WhatsApp'tan gönderin; boyutu, rengi ve boyalı mı "
                   "olacağını yazın. Dosyayı kontrol edip fiyatı ve süreyi söylüyoruz.",
                   "Gram başına fiyat değişken: malzemeye, baskı kalitesine ve parçanın "
                   "zorluğuna göre değişiyor. Boyama isterseniz boyama ücreti ayrıca ekleniyor. "
                   "Çok küçük ve ince detaylı parçaları reçineyle basıyoruz, o da maliyeti "
                   "artırıyor. Lütfen dosyanızı gönderip fiyat teklifi alınız."]},
            {"h2": "Dosyanız yoksa",
             "p": ['Elinizde yalnız bir fotoğraf ya da fikir varsa <a href="/3d-modelleme/">modeli '
                   "biz çıkarıyoruz</a>. Modelin videosunu gönderiyoruz, onaylarsanız baskıya "
                   "geçiyoruz. Kişiye özel figürlerin, maketlerin ve anahtarlıkların çoğu böyle "
                   "üretiliyor."]},
            {"h2": "Malzeme",
             "p": ['Dekor ve hediyelikte PLA, dayanım isteyen parçalarda PETG, esnek parçalarda TPU, '
                   "ince detayda reçine. Hangi işte hangisi, "
                   '<a href="/ankara-3d-baski/">Ankara 3D baskı sayfasındaki tabloda</a>.']},
            {"h2": "Nasıl ilerliyoruz?", "liste": SUREC},
        ],
        "sss": [
            ("Hangi dosya biçimlerini basıyorsunuz?",
             "STL, 3MF ve OBJ. Dosyanızı gönderdiğinizde baskıya uygun mu diye kontrol ediyoruz."),
            ("STL baskı fiyatı nasıl hesaplanıyor?",
             "Gram başına fiyat değişken; malzemeye, kaliteye ve parçanın zorluğuna göre "
             "belirleniyor. Boyama ve reçine baskı ayrıca fiyatlanıyor. Dosyayı gördüğümüzde "
             "fiyat teklifi veriyoruz."),
            ("Dosyam yok, ne yapmalıyım?",
             "Fotoğrafı ya da fikri gönderin, modeli biz çıkaralım. Modelin videosunu onayınıza sunuyoruz."),
            ("Teslimat ne kadar sürer?", SURE),
        ],
    },
    {
        "slug": "3d-yazici-egitimi",
        "title": "3D Yazıcı Kursu Ankara | Online ve Yüz Yüze Eğitim",
        "desc": "3D yazıcı kullanımı, baskı ayarları, boyama teknikleri ve 3D baskıyla iş kurma "
                "eğitimi. Online ya da Ankara'da yüz yüze; konuya göre fiyat teklifi veriyoruz.",
        "h1": "3D yazıcı kursu ve eğitimi",
        "lead": "Yazıcıyı aldınız ama verim alamıyor musunuz, ya da 3D baskıyla iş kurmak mı "
                "istiyorsunuz? Kendi atölyemizde her gün yaptığımız işi birebir anlatıyoruz.",
        "sema": "Service",
        "sema_ad": "3D yazıcı eğitimi",
        "bolumler": [
            {"h2": "Hangi eğitimleri veriyoruz?",
             "kartlar": [
                 ("Hobi kullanımı",
                  "Yazıcının kurulumu, dilimleme (slicer) ayarları, ilk baskılar ve sık görülen "
                  "baskı hataları. Genelde 1 saat yetiyor."),
                 ("Ticari kullanım",
                  "3D baskıyla iş kurmak isteyenler için: hangi ürünler satıyor, fiyatlandırma, "
                  "piyasanın dinamikleri ve iş fikirleri. Genelde 2 saat."),
                 ("Boyama teknikleri",
                  "Figür boyamada farklı teknikler, uygulamalı. Grup hâlinde 2-2,5 saat süren "
                  "bir organizasyon olarak da yapıyoruz."),
             ]},
            {"h2": "Online mı, yüz yüze mi?",
             "p": ["İkisi de olur. Online eğitimi görüntülü görüşmeyle, gerekirse bilgisayarınıza "
                   "bağlanıp ekran üzerinden yapıyoruz. Ankara'daysanız yüz yüze de çalışabiliyoruz.",
                   "Kurum ve şirketlere de eğitim veriyoruz; kişi sayısını ve konuyu yazın, programı "
                   "birlikte çıkaralım."]},
            {"h2": "Ücret",
             "p": ["Saatlik ücret değişken: konuya, süreye, kişi sayısına ve online ya da yüz "
                   "yüze olmasına göre belirleniyor. Lütfen ne öğrenmek istediğinizi yazıp "
                   "fiyat teklifi alınız."]},
        ],
        "sss": [
            ("3D yazıcı kursu fiyatları ne kadar?",
             "Ücret değişken: konuya, süreye, kişi sayısına ve online ya da yüz yüze olmasına "
             "göre belirleniyor. Ne öğrenmek istediğinizi yazın, fiyat teklifi verelim."),
            ("Eğitim kaç saat sürüyor?",
             "Hobi amaçlı kullanım için genelde 1 saat, ticari kullanım için 2 saat yetiyor."),
            ("Online eğitim nasıl oluyor?",
             "Görüntülü görüşmeyle; gerekirse bilgisayarınıza bağlanıp ayarları sizin ekranınızda "
             "birlikte yapıyoruz."),
            ("YouTube'dan izleyerek öğrenemez miyim?",
             "Temel kullanımı öğrenebilirsiniz; ama ayar, boyama ve satış tarafı uygulamayla oturuyor. "
             "Eğitimde kendi atölyemizde kullandığımız yöntemleri anlatıyoruz."),
        ],
    },
    {
        "slug": "3d-yazici-tamiri-ankara",
        "title": "3D Yazıcı Tamiri Ankara | Bakım ve Arıza | 3dartolyemiz",
        "desc": "Ankara içinde 3D yazıcı tamiri ve bakımı. Yazıcınızın modelini ve sorunu "
                "WhatsApp'tan yazın, ne yapılabileceğini ve ücretini konuşalım.",
        "h1": "Ankara'da 3D yazıcı tamiri",
        "lead": "Atölyemizde her gün birden fazla 3D yazıcıyla üretim yapıyoruz. Ankara içinde "
                "arızalı ya da verimsiz çalışan yazıcıların tamirini ve bakımını da üstleniyoruz.",
        "sema": "Service",
        "sema_ad": "3D yazıcı tamiri",
        "bolumler": [
            {"h2": "Nasıl ilerliyoruz?",
             "liste": [
                 "Yazıcınızın markasını, modelini ve sorunu WhatsApp'tan yazın; varsa fotoğraf ya da "
                 "kısa bir video ekleyin.",
                 "Sorunu dinleyip ne yapılabileceğini ve yaklaşık ücreti söylüyoruz.",
                 "Ankara içinde yazıcıya bakıyor, onarımı ya da bakımı yapıyoruz.",
             ]},
            {"h2": "Hangi sorunlar için?",
             "p": ["Baskının tablaya tutmaması, tıkanan nozül, filament beslemesinin takılması, "
                   "kalibrasyon ve baskı kalitesi sorunları gibi. Parça değişimi gerekiyorsa bunu "
                   "baştan söylüyoruz."]},
            {"h2": "Bize yazmadan önce deneyebilecekleriniz",
             "p": ["Sorunların bir kısmı ayarla çözülüyor. Tablayı sabunlu suyla ya da izopropil "
                   "alkolle temizlemek, filamenti kurutmak ve ilk katman yüksekliğini (Z ofset) "
                   "kontrol etmek tablaya tutmama ve ince tel sorunlarının çoğunu gideriyor. Sık "
                   "görülen on sorunu ve çözümlerini <a href=\"/blog/3d-baski-hatalari-ve-cozumleri/\">"
                   "baskı hataları rehberimizde</a> topladık.",
                   "Ayarlarla düzelmeyen, sürekli tekrarlayan ya da yazıcının hiç çalışmadığı "
                   "durumlarda sorun çoğu zaman donanımdadır: aşınmış nozul, arızalı fan, gevşemiş "
                   "kayış, bozuk sensör. Bu noktada yazıcıya bakmamız gerekiyor."]},
            {"h2": "Ücret",
             "p": ["Arızaya göre değişiyor; yazıcıyı ve sorunu görmeden kesin fiyat veremiyoruz. "
                   "Sorunu yazdığınızda yaklaşık bir tutar söylüyoruz."]},
            {"h2": "Tamirden sonra",
             "p": ["Yazıcınızı kendiniz daha verimli kullanmak isterseniz <a href=\"/3d-yazici-egitimi/\">"
                   "3D yazıcı eğitimi</a> de veriyoruz: dilimleme ayarları, bakım ve sık görülen "
                   "hatalar. Yeni bir yazıcı almayı düşünüyorsanız <a href=\"/blog/3d-yazici-alirken-dikkat/\">"
                   "3D yazıcı alırken dikkat edilmesi gerekenler</a> yazımız yol gösterir."]},
        ],
        "sss": [
            ("Ankara dışına tamir hizmeti veriyor musunuz?",
             "Tamir hizmetimiz Ankara içinde. Kullanım ve ayar sorunları için online eğitim "
             "verebiliyoruz."),
            ("Tamir ne kadar tutar?",
             "Arızaya ve parça gerekip gerekmediğine göre değişiyor. Sorunu yazdığınızda yaklaşık "
             "tutarı söylüyoruz."),
        ],
    },
    {
        # 16.12.2026 arastirmasi: "sevgiliye 3d figur", "kisiye ozel sevgililer gunu
        # hediyesi" aramalarinda rakiplerin ozel gun sayfasi ve son siparis tarihi var,
        # bizde yoktu. Olgular: hediye fikirleri yazisi (cift figuru en cok istenen),
        # figur sayfasi (15-20 cm, fotograf), harita sayfasi (anlamli yer), urun
        # kayitlari (kedili hediyede kaideye isim/tarih, sarilan kedi-kopek anahtarligi).
        "slug": "sevgililer-gunu-hediyesi",
        "title": "Sevgililer Günü Hediyesi | Kişiye Özel 3D Figür ve Harita",
        "desc": "Sevgiliye kişiye özel hediye: fotoğraftan çift figürü, tanıştığınız yerin 3D "
                "haritası, isimli tasarımlar. Ankara'da üretim, Türkiye geneli kargo.",
        "h1": "Kişiye özel Sevgililer Günü hediyesi",
        "lead": "İkinizin fotoğrafından bir figür, tanıştığınız sokağın kabartma haritası ya da "
                "kaidesinde isminizin yazdığı bir tasarım. Hepsini Ankara'daki atölyemizde "
                "modelleyip basıyoruz.",
        "sema": "Service",
        "sema_ad": "Kişiye özel Sevgililer Günü hediyesi",
        "bolumler": [
            {"h2": f"{SEVGILI['yil']} Sevgililer Günü için son sipariş tarihi",
             "p": [SEVGILI_SON + " Erken yazarsanız modeli onaylamadan önce değişiklik için de "
                   "zamanımız kalıyor."]},
            {"h2": "Sevgiliye ne hediye edilir?",
             "kartlar": [
                 ("Fotoğraftan çift figürü",
                  "İkinizin bir fotoğrafından, pop tarzı sevimli ya da gerçekçi oranlı figür. Kişi "
                  "figürlerini genelde 15-20 cm yapıyor, elle boyuyoruz. "
                  '<a href="/kisiye-ozel-3d-figur/">Kişiye özel figür</a>.'),
                 ("Tanıştığınız yerin haritası",
                  "Tanıştığınız mahalle, ilk buluştuğunuz sokak ya da evlendiğiniz şehir: sokakları "
                  "kabartma basıyor, o noktayı işaretliyor, altına isimlerinizi ve tarihi yazıyoruz. "
                  '<a href="/3d-harita-rota-maketi/">3D harita</a>.'),
                 ("Evcil hayvanınızla",
                  "Kedinizin ya da köpeğinizin figürü, ya da ikisinin sarılır hâlde durduğu tek "
                  'anahtarlık. <a href="/etiket/evcil-hayvan-figuru/">Evcil hayvan figürleri</a>.'),
                 ("Hazır tasarımlar",
                  "Kedili Sevgililer Günü hediyesinin kaidesine isim ya da tarih ekliyoruz. Takı "
                  'kutuları ve gece lambaları da var. <a href="/etiket/hediye/">Bütün hediyeler</a>.'),
             ]},
            {"h2": "Sevgililer Günü için seçtiklerimiz",
             "urun_kartlari": ["kedili-sevgililer-gunu-hediyesi", "kisiye-ozel-artopop-aile-figuru",
                               "evcil-hayvan-anahtarlik", "kisiye-ozel-kedi-figuru",
                               "kisiye-ozel-kopek-figuru", "ay-gorunumlu-lamba",
                               "gece-gunduz-taki-kutusu", "artopop-kendin-boya-kutusu"]},
            {"h2": "Ne göndermeniz gerekiyor?",
             "liste": ["Figür için: yüzlerin net göründüğü bir fotoğraf; birden fazla açı varsa "
                       "benzerlik daha yüksek çıkıyor.",
                       "Harita için: yerin adresi ya da haritada işaretlediğiniz nokta.",
                       "Yazı: isimler, tarih ya da kısa bir not.",
                       "Teslim: kargoyla mı, Ankara içinde elden mi?"]},
            {"h2": "Nasıl ilerliyoruz?", "liste": SUREC},
            {"h2": "Fiyat",
             "p": [TEKLIF + " Fiyatı ürünün boyu, kişi sayısı, detay ve boya işçiliği belirliyor. "
                   "Fotoğrafı ya da fikrinizi WhatsApp'tan gönderin, size özel teklifi verelim."]},
        ],
        "sss": [
            ("Sevgililer Günü'ne yetişmesi için en geç ne zaman sipariş vermeliyim?", SEVGILI_SON),
            ("Sevgiliye kişiye özel ne hediye alınır?",
             "Fotoğrafınızdan çift figürü, tanıştığınız yerin kabartma 3D haritası, evcil "
             "hayvanınızın figürü ya da kaidesine isim ve tarih yazılan bir tasarım. Hepsini "
             "sizin fotoğrafınıza ve isteğinize göre üretiyoruz."),
            ("Çift figürü için nasıl bir fotoğraf gerekiyor?",
             "İkinizin de yüzünün net göründüğü bir fotoğraf yeterli. Birden fazla açı varsa "
             "benzerlik daha yüksek çıkıyor."),
            SSS_ODEME,
            ("Ankara dışına gönderiyor musunuz?",
             "Evet, Türkiye'nin her yerine güvenli kargo ile gönderiyoruz. Ankara içindeyseniz "
             "elden de teslim edebiliyoruz."),
        ],
    },
]

DIGER_AD = {s["slug"]: s["h1"] for s in SAYFALAR}

# --------------------------------------------------------------------- kabuk

kaynak = io.open(KOK / "index.html", encoding="utf-8").read()

bas = kaynak[kaynak.index("<body"):kaynak.index("<main")]
son = kaynak[kaynak.index("</main>"):]
head = kaynak[:kaynak.index("<body")]


def koke_cevir(parca: str) -> str:
    """Alt sayfada calisan mutlak yollar."""
    parca = parca.replace('href="#top"', 'href="/"')
    parca = re.sub(r'href="#(?!main\b)([\w-]+)"', r'href="/#\1"', parca)
    parca = parca.replace('src="assets/', 'src="/assets/')
    parca = parca.replace('href="assets/', 'href="/assets/')
    return parca


bas = koke_cevir(bas)
son = koke_cevir(son)


# Bing Site Scan ve Google sonuc sayfasi siniri: baslik 70, aciklama 160
# karakteri asarsa kesiliyor (08.10.2026 denetiminde 33 baslik, 65 aciklama
# asiyordu). Sinir burada DENETLENIR; asan sayfa derlemeyi durdurur.
BASLIK_SINIR = 70
ACIKLAMA_SINIR = (70, 160)


def ilk_sigan(adaylar: list, sinir: int) -> str:
    """Uzundan kisaya dizilmis adaylardan sinira ilk sigani."""
    for a in adaylar:
        if len(a) <= sinir:
            return a
    raise SystemExit(f"Hicbir aday {sinir} karaktere sigmiyor: {adaylar[-1]}")


def ld(bloklar) -> str:
    return "".join('\n  <script type="application/ld+json">\n'
                   + json.dumps(b, ensure_ascii=False, indent=2) + "\n  </script>" for b in bloklar) + "\n"


def head_yap(baslik: str, aciklama: str, url: str, bloklar=(),
             og_baslik: str | None = None, og_gorsel: str | None = None, og_tur: str = "website") -> str:
    """Ana sayfanin head'inden alt sayfa head'i: baslik, aciklama, canonical, OG ve sema."""
    if len(baslik) > BASLIK_SINIR:
        raise SystemExit(f"Baslik {len(baslik)} karakter (> {BASLIK_SINIR}): {baslik}")
    if not ACIKLAMA_SINIR[0] <= len(aciklama) <= ACIKLAMA_SINIR[1]:
        raise SystemExit(f"Aciklama {len(aciklama)} karakter {ACIKLAMA_SINIR}: {url}")
    og_baslik = og_baslik or baslik
    # Nitelik degerine cift tirnak girerse meta etiketi kirilir (babalar gunu
    # anahtarliginda aciklama 25 karaktere dusmustu).
    for deger in (baslik, aciklama, og_baslik):
        if '"' in deger or "<" in deger:
            raise SystemExit(f"Baslik/aciklamada cift tirnak ya da < var: {deger}")
    h = head
    h = re.sub(r"<title>.*?</title>", f"<title>{baslik}</title>", h, count=1, flags=re.S)
    for alan in ['name="description"', 'property="og:description"', 'name="twitter:description"']:
        h = re.sub(rf'({alan} content=")[^"]*(")', lambda m: m.group(1) + aciklama + m.group(2), h, count=1)
    for alan in ['property="og:title"', 'name="twitter:title"']:
        h = re.sub(rf'({alan} content=")[^"]*(")', lambda m: m.group(1) + og_baslik + m.group(2), h, count=1)
    h = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), h, count=1)
    h = re.sub(r'(<meta property="og:url" content=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), h, count=1)
    h = re.sub(r'(<meta property="og:type" content=")[^"]*(")', lambda m: m.group(1) + og_tur + m.group(2), h, count=1)
    if og_gorsel:
        # Ürüne ait görsel, genel logo kartının boyut/açıklamasını devralmasın.
        h = re.sub(r'<meta (?:property="og:image:(?:type|width|height|alt)"|name="twitter:image:alt") content="[^"]*">\n?', '', h)
        h = re.sub(r'(<meta property="og:image" content=")[^"]*(")',
                   lambda m: m.group(1) + ALAN + og_gorsel + m.group(2), h, count=1)
        h = re.sub(r'(<meta name="twitter:image" content=")[^"]*(")',
                   lambda m: m.group(1) + ALAN + og_gorsel + m.group(2), h, count=1)
    h = h.replace('href="assets/', 'href="/assets/').replace('src="assets/', 'src="/assets/')
    # ana sayfanin semalari alt sayfaya tasinmasin
    h = re.sub(r'\s*<script type="application/ld\+json">.*?</script>', "", h, flags=re.S)
    # Sema </head> ICINE girer: eskiden head kapandiktan sonra yaziliyordu ve
    # arkasindan basibos bir <body> geliyordu (26 sayfada gecersiz isaretleme).
    return h.replace("</head>", ld(bloklar) + "\n</head>", 1)


def head_uret(s: dict) -> str:
    return head_yap(s["title"], s["desc"], f"{ALAN}/{s['slug']}/", sema_bloklari(s))


def sema_bloklari(s: dict) -> list:
    url = f"{ALAN}/{s['slug']}/"
    bloklar = [{
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Ana sayfa", "item": ALAN + "/"},
            {"@type": "ListItem", "position": 2, "name": s["h1"], "item": url},
        ]}, {
        "@context": "https://schema.org", "@type": "Service",
        "name": s["sema_ad"], "description": s["desc"], "url": url,
        "serviceType": s["sema_ad"],
        "areaServed": [{"@type": "City", "name": "Ankara"}, {"@type": "Country", "name": "Türkiye"}],
        "provider": {"@type": "LocalBusiness", "@id": ALAN + "/#isletme", "name": "3dartolyemiz", "url": ALAN + "/",
                     "telephone": "+905441885744",
                     "address": {"@type": "PostalAddress",
                                 "streetAddress": "Mehmet Akif Ersoy Mahallesi 266.Cad No:4",
                                 "addressLocality": "Yenimahalle", "addressRegion": "Ankara",
                                 "postalCode": "06200", "addressCountry": "TR"}},
    }]
    if s.get("sss"):
        bloklar.append({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": c}} for q, c in s["sss"]]})
    return bloklar


def bolum_uret(b: dict) -> str:
    p = [f'    <div class="section-head reveal"><h2>{b["h2"]}</h2></div>']
    for metin in b.get("p", []):
        p.append(f'    <p class="sayfa-metin reveal">{metin}</p>')
    if b.get("liste"):
        p.append('    <ul class="sayfa-liste reveal">')
        p += [f"      <li>{x}</li>" for x in b["liste"]]
        p.append("    </ul>")
    if b.get("kartlar"):
        p.append('    <div class="card-grid">')
        for ad, metin in b["kartlar"]:
            p.append(f'      <div class="card reveal"><h3>{ad}</h3><p>{metin}</p></div>')
        p.append("    </div>")
    if b.get("urun_kartlari"):
        p.append('    <div class="product-grid">')
        p += [urun_karti(URUN[sl]) for sl in b["urun_kartlari"]]
        p.append("    </div>")
    if b.get("tablo"):
        t = b["tablo"]
        p.append('    <div class="fiyat-tablo reveal"><table>')
        p.append("      <thead><tr>" + "".join(f"<th>{x}</th>" for x in t["basliklar"]) + "</tr></thead>")
        p.append("      <tbody>")
        for satir in t["satirlar"]:
            p.append("        <tr>" + "".join(f"<td>{x}</td>" for x in satir) + "</tr>")
        p.append("      </tbody></table></div>")
    return "\n".join(p)


#: Hizmet sayfalarinin ilk ekranindaki bilgi kutusu. Her deger ayni sayfanin metninde yazili.
KUNYE = {
    'ankara-3d-baski': [('Malzeme', 'Reçine, PLA, PETG, TPU'), ('Hazırlık', 'Genellikle 3-7 gün'), ('Teslim', "Ankara'da elden, Türkiye'ye kargo"), ('Gereken', 'Dosya, fotoğraf ya da fikir')],
    'kisiye-ozel-3d-figur': [('Boy', 'Genelde 15-20 cm'), ('Hazırlık', 'Genellikle 3-7 gün'), ('Boya', 'Elle; isterseniz boyasız'), ('Gereken', 'Yüzün net göründüğü bir fotoğraf')],
    '3d-baski-maket': [('Boy', 'Genelde 20 cm'), ('Hazırlık', 'Genellikle 3-7 gün'), ('Boya', 'Elle; plakası ve platformuyla'), ('Gereken', 'Aracınızın fotoğrafı')],
    '3d-harita-rota-maketi': [('Hazırlık', 'Genellikle 3-7 gün'), ('Teslim', "Ankara'da elden, Türkiye'ye kargo"), ('Gereken', 'GPX dosyası ya da rota görüntüsü'), ('Üstünde', 'Rota, ad, mesafe ve tarih')],
    'dogum-gunu-boyama-atolyesi': [('Süre', 'Ortalama 45 dakika'), ('Grup', '8-10 çocuk'), ('Yaş', '5-12 için ideal'), ('Malzeme', 'Boya ve figürler dahil')],
    'stl-dosyasi-bastirma': [('Dosya', 'STL, 3MF ya da OBJ'), ('Malzeme', 'Reçine, PLA, PETG, TPU'), ('Hazırlık', 'Genellikle 3-7 gün'), ('Teslim', "Ankara'da elden, Türkiye'ye kargo")],
    '3d-yazici-egitimi': [('Süre', 'Hobi 1 saat, ticari 2 saat'), ('Yer', "Online ya da Ankara'da yüz yüze")],
    "sevgililer-gunu-hediyesi": [("Kargoyla son sipariş", SEVGILI["kargo"]), ("Elden son sipariş", SEVGILI["elden"]),
                                 ("Figür boyu", "Genelde 15-20 cm"), ("Gereken", "İkinizin net bir fotoğrafı")],
}
#: Modeli musteri icin cizdigimiz isler (SSS_ODEME ile ayni soz).
ONAY_SOZU = "Modelin videosunu görüp onaylamadan ödeme almıyoruz."
ONAYLI = {"kisiye-ozel-3d-figur", "3d-baski-maket", "3d-harita-rota-maketi", "sevgililer-gunu-hediyesi"}


def govde_uret(s: dict) -> str:
    parcalar = [f'''<main id="main">
  <section class="hero hero--sayfa">
    <div class="container">
      <nav class="kirinti" aria-label="Konum"><a href="/">Ana sayfa</a> <span>/</span> <span>{s["h1"]}</span></nav>
      <h1>{s["h1"]}</h1>
      <p class="lead">{s["lead"]}</p>
      <div class="hero-ctas"><a class="btn btn-primary" href="{TEL}" target="_blank" rel="noopener">WhatsApp'tan yaz</a>{instagram_dugmesi()}</div>
      {f'<p class="soz">{ONAY_SOZU}</p>' if s["slug"] in ONAYLI else ""}
      {kunye(KUNYE[s["slug"]]) if s["slug"] in KUNYE else ""}
    </div>
  </section>

  <section>
    <div class="container">''']
    parcalar.append(gorseller.hizmet(s["slug"]))
    parcalar += [bolum_uret(b) for b in s["bolumler"]]
    hikayeler = {"ankara-3d-baski": ["story-recine", "story-sla"],
                 "kisiye-ozel-3d-figur": ["story-sla"],
                 "stl-dosyasi-bastirma": ["story-recine"]}.get(s["slug"])
    if hikayeler:
        parcalar.append(blog.hikayeler_html(hikayeler))
    parcalar.append("    </div>\n  </section>")

    if s.get("sss"):
        sss = "\n".join(
            f'        <details class="faq-item"><summary>{q}</summary><p>{c}</p></details>'
            for q, c in s["sss"])
        parcalar.append(f'''
  <section class="section--alt" id="sss">
    <div class="container">
      <div class="section-head reveal"><span class="eyebrow">Merak Edilenler</span><h2>Sıkça sorulan sorular</h2></div>
      <div class="faq reveal">
{sss}
      </div>
    </div>
  </section>''')

    digerleri = "\n".join(
        f'        <li><a href="/{sl}/">{ad}</a></li>'
        for sl, ad in DIGER_AD.items() if sl != s["slug"])
    parcalar.append(f'''
  <section>
    <div class="container">
      <div class="section-head reveal"><h2>Diğer hizmetlerimiz</h2></div>
      <ul class="sayfa-liste reveal">
{digerleri}
        <li><a href="/urun/">Ürün kataloğu</a></li>
      </ul>
    </div>
  </section>''')
    return "\n".join(parcalar) + "\n"


# --------------------------------------------------------------------- urun sayfalari
# Google kurali: urun zengin sonucu YALNIZCA tek urune odakli sayfada gecerli.
# Birden cok urunu listeleyen sayfada Product isaretlemesi "gecersiz oge" sayiliyor
# (Search Console bunu bildirdi). Bu yuzden her katalog urunu kendi sayfasini alir,
# ana sayfadaki ItemList ise ozet bicime duser: yalnizca @type, position ve url.

#: Secimler yalniz WhatsApp taslagina eklenir; siteye hicbir sey kaydedilmez (main.js).
TEKLIF_FORMU = """          <form class="teklif" hidden>
            <p class="teklif-bas">Mesaja ayrıntı ekleyin (isteğe bağlı)</p>
            <label>Boy <input name="boy" placeholder="örn. 15 cm" autocomplete="off"></label>
            <label>Adet <input name="adet" type="number" min="1" inputmode="numeric" placeholder="1"></label>
            <label>Boya <select name="boya"><option value="">Seçin</option><option>Elle boyalı</option><option>Boyasız</option></select></label>
            <label>Gereken tarih <input name="tarih" type="date"></label>
          </form>
"""


def benzer_isler(u: dict) -> str:
    """En dar ortak etiketten siradaki dort is; halka oldugu icin her urun baglanti alir."""
    gruplar = sorted((g for g in (etiket_urunleri(e) for e in u["etiketler"]) if len(g) > 4), key=len)
    grup = gruplar[0] if gruplar else URUNLER
    k = next(i for i, x in enumerate(grup) if x["slug"] == u["slug"])
    secilen = [grup[(k + n) % len(grup)] for n in range(1, 5)]
    return ('\n  <section class="section--alt">\n    <div class="container">\n'
            '      <div class="section-head"><h2>Benzer işler</h2></div>\n'
            '      <div class="product-grid">\n' + "\n".join(urun_karti(x) for x in secilen) +
            '\n      </div>\n      <p class="katalog-tumu"><a class="btn btn-secondary" href="/urun/">'
            'Tüm ürün kataloğu</a></p>\n    </div>\n  </section>\n')


def urun_sayfasi(u: dict) -> str:
    url = f"{ALAN}/urun/{u['slug']}/"
    semalar = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Ana sayfa", "item": ALAN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Ürünler", "item": ALAN + "/urun/"},
            {"@type": "ListItem", "position": 3, "name": u["ad"], "item": url}]},
        {"@context": "https://schema.org", "@type": "Product",
         "name": u["ad"], "description": u["aciklama"], "url": url,
         "image": ALAN + u["gorsel"], "category": u["kategori"],
         "brand": {"@type": "Brand", "name": "3dartolyemiz"},
         # 04.09 bildirimi "genel tanimlayici verilmemis" diyordu; marka vardi,
         # eksik olan urun tanimlayicisiydi. Slug urunun kendi kimligi.
         "sku": u["slug"],
         "@id": url + "#urun", "mainEntityOfPage": url},
        # Fiyat yazilmadigi icin (kisiye ozel teklif) Offer, stok veya musteri puani
        # uretmeyiz. Product aciklayici kalir; urun zengin sonucu beklenmez.
    ]
    baslik = ilk_sigan([f"{u['ad']} | Kişiye Özel 3D Baskı | 3dartolyemiz",
                        f"{u['ad']} | 3dartolyemiz", u["ad"]], BASLIK_SINIR)
    aciklama = ilk_sigan([
        f"{u['ad']}: {u['aciklama']} Ankara'da üretim, Türkiye geneli kargo; kişiye özel fiyat teklifi.",
        f"{u['ad']}: {u['aciklama']} Ankara'da üretim, Türkiye geneli kargo.",
        f"{u['ad']}: {u['aciklama']}",
        f"{u['aciklama']}"], ACIKLAMA_SINIR[1])
    h = head_yap(baslik, aciklama, url, semalar, og_baslik=u["ad"], og_gorsel=u["gorsel"])

    govde = (
        '<main id="main">\n'
        '  <section class="hero hero--sayfa">\n    <div class="container">\n'
        '      <nav class="kirinti" aria-label="Konum"><a href="/">Ana sayfa</a> <span>/</span> '
        '<a href="/urun/">Ürünler</a> <span>/</span> <span>' + u["ad"] + '</span></nav>\n'
        '      <h1>' + u["ad"] + '</h1>\n'
        '      <p class="lead">' + u["aciklama"] + '</p>\n'
        '    </div>\n  </section>\n\n'
        '  <section>\n    <div class="container">\n      <div class="urun-detay">\n'
        '        <img class="urun-gorsel" src="' + u["gorsel"] + '" alt="' + u["alt"] + '" '
        'srcset="' + u["kart_gorsel"] + ' 450w, ' + u["gorsel"] + ' 900w" '
        'sizes="(min-width:760px) 420px, calc(100vw - 40px)" '
        'width="900" height="1200" loading="eager" fetchpriority="high" decoding="async">\n'
        '        <div class="urun-bilgi">\n'
        '          <span class="tag">' + u["kategori"] + '</span>\n'
        '          <div class="price-badge price-badge--teklif">' + TEKLIF + '</div>\n'
        '          <span class="price-note">' + u["not"] + '</span>\n'
        '          ' + urun_kunyesi(u) + '\n'
        '          <div class="hero-ctas"><a class="btn btn-primary" href="' + u["wa"] + '" target="_blank" rel="noopener">'
        'WhatsApp\'tan fiyat teklifi al</a>' + instagram_dugmesi() + '</div>\n'
        + TEKLIF_FORMU +
        '          <ul class="etiketler" aria-label="Etiketler">'
        + "".join(f'<li><a href="/etiket/{e}/">{ETIKET[e]["ad"]}</a></li>' for e in u["etiketler"])
        + '</ul>\n'
        '        </div>\n      </div>\n    </div>\n  </section>\n'
        # 21.09.2026: urun sayfalarinin ~230 kelimesi 21 urunde AYNIYDI
        # ve Google hicbirini dizine almadi. Ture ozgu uretim anlatimi +
        # SSS burada eklenir; olgular sitenin kendi sayfalarindan gelir.
        + gorseller.urun(u['slug']) + urun_icerik(u) + uretim_notu_html(u) +
        benzer_isler(u))
    return h + bas + govde + son


def uretim_notu_html(u: dict) -> str:
    not_ = u.get("uretim_notu")
    if not not_:
        return ""
    return (f'<section class="section--alt"><div class="container">'
            f'<div class="section-head"><h2>Bu çalışmanın atölye notu</h2></div>'
            f'<p class="sayfa-metin">{not_["metin"]}</p>'
            f'<p class="uretim-kaynak"><time datetime="{not_["tarih"]}">{blog.tarih_metni(not_["tarih"])}</time>'
            ' tarihli Instagram paylaşımımızdan.</p>'
            f'{instagram_dugmesi()}</div></section>')


def urun_karti(u: dict) -> str:
    return (
        '        <div class="product-card reveal">\n'
        '          <div class="product-media">\n'
        '            <img src="' + u["kart_gorsel"] + '" alt="' + u["alt"] + '" width="450" '
        'height="600" loading="lazy" decoding="async">\n'
        '            <span class="tag">' + u["kategori"] + '</span>\n'
        '          </div>\n'
        '          <div class="product-body">\n'
        '            <h3><a href="/urun/' + u["slug"] + '/">' + u["ad"] + '</a></h3>\n'
        '            <p>' + u["aciklama"] + '</p>\n'
        '            <span class="price-note">' + u["not"] + '</span>\n'
        '          </div>\n'
        '        </div>')



def urun_dizini(urunler: list) -> str:
    """/urun/ liste sayfasi: 21 urun tek sayfada, her biri kendi sayfasina baglı.

    Eskiden /urun/ 403 donuyordu; urunlere yalnizca ana sayfadaki katalog
    izgarasindan tek baglanti gidiyordu ve urun kirintisinin "Ürünler" basamagi
    bir capaya (/#urunler) isaret ediyordu.
    """
    url = f"{ALAN}/urun/"
    semalar = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Ana sayfa", "item": ALAN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Ürünler", "item": url}]},
        {"@context": "https://schema.org", "@type": "ItemList",
         "name": "3dartolyemiz ürün kataloğu", "url": url,
         "numberOfItems": len(urunler),
         "itemListElement": [
             {"@type": "ListItem", "position": i, "url": f"{ALAN}/urun/{u['slug']}/"}
             for i, u in enumerate(urunler, 1)]},
    ]
    baslik = f"3D Baskı Ürünleri | {len(urunler)} Kişiye Özel Çalışma | 3dartolyemiz"
    aciklama = (f"Ankara'da ürettiğimiz {len(urunler)} 3D baskı çalışması: figür, maket, anahtarlık, "
                "pasta süsü, boyama seti ve ev dekoru. Kişiye özel fiyat teklifi.")
    h = head_yap(baslik, aciklama, url, semalar, og_baslik=f"3D baskı ürünleri ({len(urunler)} çalışma)")


    # 08.10.2026: 149 urunun hepsi tek izgarada sayfayi 155 KB / 207 baglantiya
    # cikariyordu (Bing Site Scan siniri 125 KB). Liste etiket bazinda onizlemeye
    # dondu: her etiketten en fazla 4 kart + "tumu" baglantisi. Her urun en az
    # bir etiket sayfasinda tam listeleniyor (asagida denetlenir).
    eksik = [u["slug"] for u in urunler if not any(e in ETIKET for e in u["etiketler"])]
    if eksik:
        raise SystemExit(f"Etiketsiz urun /urun/ sayfasindan erisilemez: {eksik}")
    gosterilen, gruplar = set(), []
    for e in ETIKETLER:
        us = etiket_urunleri(e["slug"])
        sec = [u for u in us if u["slug"] not in gosterilen][:4]
        gosterilen |= {u["slug"] for u in sec}
        gruplar.append(
            f'      <div class="section-head reveal katalog-grup"><h2>{e["ad"]}</h2>'
            f'<p>{len(us)} çalışma</p></div>\n'
            '      <div class="product-grid">\n' + "\n".join(urun_karti(u) for u in sec) + '\n      </div>\n'
            f'      <p class="katalog-tumu"><a class="btn btn-secondary" href="/etiket/{e["slug"]}/">'
            f'Tümünü gör: {e["ad"]} ({len(us)})</a></p>')

    govde = (
        '<main id="main">\n'
        '  <section class="hero hero--sayfa">\n    <div class="container">\n'
        '      <nav class="kirinti" aria-label="Konum"><a href="/">Ana sayfa</a> <span>/</span> '
        '<span>Ürünler</span></nav>\n'
        '      <h1>3D baskı ürünleri</h1>\n'
        '      <p class="lead">Ankara Yenimahalle\'deki atölyemizde ürettiğimiz '
        + str(len(urunler)) + ' çalışma. Hepsi siparişe göre üretiliyor; ölçü, renk ve '
        'kişiselleştirme isteğe göre değişebilir.</p>\n'
        '      <p class="price-badge price-badge--teklif">' + TEKLIF + '</p>\n'
        '    </div>\n  </section>\n\n'
        '  <section>\n    <div class="container">\n'
        '      <div class="katalog-ara" hidden><label for="katalog-q">Katalogda ara</label>'
        '<input id="katalog-q" type="search" placeholder="Örn. kedi, Porsche, lamba" autocomplete="off">'
        '<p id="katalog-say" role="status"></p><div class="product-grid" id="katalog-sonuc"></div></div>\n'
        + etiket_dugmeleri() + '\n'
        + "\n".join(gruplar) + '\n'
        '    </div>\n  </section>\n\n'
        # Eski magazanin 61 adresi buraya 301'leniyor ve o aramalarin hepsi
        # TEKIL urun aramasi ("ronaldo funko pop" 168 gosterim, konum 6-9;
        # "garfield figur"; "sanji figure"). Listede o urun yok; arayan kisi
        # bos donmesin diye siparise gore uretim burada soyleniyor. Yeni bir
        # iddia degil: urun sayfalari ve /kisiye-ozel-3d-figur/ zaten boyle diyor.
        '  <section>\n    <div class="container">\n'
        '      <div class="section-head reveal"><h2>Aradığınız ürün listede yok mu?</h2></div>\n'
        '      <p class="lead reveal">Listedeki çalışmalar atölyede ürettiklerimizden bir '
        'seçki; üretebildiklerimizin tamamı değil. İstediğiniz figürü, maketi ya da '
        'hediyeliği de yapıyoruz: elinizde hazır bir model varsa basıyoruz, yoksa '
        'fotoğraftan veya tarifinizden sıfırdan tasarlıyoruz. Ölçü, renk ve fiyatı '
        'yazışırken netleştiriyoruz.</p>\n'
        '      <div class="hero-ctas reveal"><a class="btn btn-primary" href="' + TEL + '" '
        'target="_blank" rel="noopener">Ne istediğinizi WhatsApp\'tan yazın</a></div>\n'
        '    </div>\n  </section>\n\n'
        '  <section class="section--alt">\n    <div class="container">\n'
        '      <div class="section-head reveal"><h2>Hizmetler</h2></div>\n'
        '      <ul class="sayfa-liste reveal">\n'
        '        <li><a href="/ankara-3d-baski/">Ankara\'da 3D baskı hizmeti</a></li>\n'
        '        <li><a href="/kisiye-ozel-3d-figur/">Kişiye özel 3D figür</a></li>\n'
        '        <li><a href="/3d-baski-maket/">Araba ve motosiklet maketi</a></li>\n'
        '        <li><a href="/3d-harita-rota-maketi/">3D harita ve koşu rotası maketi</a></li>\n'
        '        <li><a href="/3d-modelleme/">3D modelleme</a></li>\n'
        '        <li><a href="/dogum-gunu-boyama-atolyesi/">Doğum günü boyama atölyesi</a></li>\n'
        '        <li><a href="/stl-dosyasi-bastirma/">STL dosyası bastırma</a></li>\n'
        '        <li><a href="/3d-yazici-egitimi/">3D yazıcı kursu</a></li>\n'
        '        <li><a href="/3d-yazici-tamiri-ankara/">Ankara\'da 3D yazıcı tamiri</a></li>\n'
        '      </ul>\n    </div>\n  </section>\n')
    return h + bas + govde + son


OK_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
          'aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')


def etiket_dugmeleri(aktif: str | None = None) -> str:
    """En cok sorulan urun turleri; sira content/etiketler.json'daki sira (Instagram
    mesajlarinda en cok sorulandan aza: 08.10.2026 olcumu)."""
    return ('      <ul class="etiketler">'
            + "".join(f'<li><a href="/etiket/{e["slug"]}/"'
                      + (' aria-current="page"' if e["slug"] == aktif else "")
                      + f'>{e["ad"]}<small>{len(etiket_urunleri(e["slug"]))}</small></a></li>'
                      for e in ETIKETLER) + "</ul>")


def etiket_sayfasi(e: dict) -> str:
    url = f"{ALAN}/etiket/{e['slug']}/"
    us = etiket_urunleri(e["slug"])
    semalar = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Ana sayfa", "item": ALAN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Ürünler", "item": ALAN + "/urun/"},
            {"@type": "ListItem", "position": 3, "name": e["ad"], "item": url}]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": e["h1"], "url": url,
         "numberOfItems": len(us),
         "itemListElement": [{"@type": "ListItem", "position": i, "url": f"{ALAN}/urun/{u['slug']}/"}
                             for i, u in enumerate(us, 1)]},
    ]
    # "baslik": aranan ifade addan farkliysa (Search Console + Google onerileriyle secildi).
    ad = e.get("baslik", e["ad"])
    baslik = ilk_sigan([f"{ad} | {len(us)} Model, Kişiye Özel | 3dartolyemiz",
                        f"{ad} | {len(us)} Model | Ankara 3D Baskı",
                        f"{ad} | {len(us)} Model | 3dartolyemiz",
                        f"{ad} Modelleri"], BASLIK_SINIR)
    ilk_cumle = e["giris"].split(". ")[0].rstrip(".") + "."
    aciklama = ilk_sigan([e["giris"], f"{ilk_cumle} {len(us)} model; kişiye özel fiyat teklifi.",
                          f"{e['ad']}: {len(us)} model. Ankara'da üretim, Türkiye geneli kargo."],
                         ACIKLAMA_SINIR[1])
    h = head_yap(baslik, aciklama, url, semalar, og_baslik=e["h1"], og_gorsel=us[0]["gorsel"])
    hizmet = DIGER_AD.get(e["hizmet"].strip("/"), "Ankara'da 3D baskı hizmeti")
    govde = (
        '<main id="main">\n'
        '  <section class="hero hero--sayfa">\n    <div class="container">\n'
        '      <nav class="kirinti" aria-label="Konum"><a href="/">Ana sayfa</a> <span>/</span> '
        '<a href="/urun/">Ürünler</a> <span>/</span> <span>' + e["ad"] + '</span></nav>\n'
        '      <h1>' + e["h1"] + '</h1>\n'
        '      <p class="lead">' + e["giris"] + '</p>\n'
        '      <p class="lead">' + str(len(us)) + ' çalışma.</p>\n'
        '      <p class="price-badge price-badge--teklif">' + TEKLIF + '</p>\n'
        '      <div class="hero-ctas"><a class="btn btn-primary" href="' + TEL + '" target="_blank" '
        'rel="noopener">WhatsApp\'tan fiyat teklifi al</a></div>\n'
        '    </div>\n  </section>\n\n'
        '  <section>\n    <div class="container">\n'
        + etiket_dugmeleri(e["slug"]) + '\n'
        '      <div class="product-grid">\n' + "\n".join(urun_karti(u) for u in us) + '\n      </div>\n'
        '    </div>\n  </section>\n\n'
        '  <section class="section--alt">\n    <div class="container">\n'
        '      <div class="section-head reveal"><h2>Aradığınız model yok mu?</h2></div>\n'
        '      <p class="sayfa-metin reveal">Buradakiler atölyede ürettiklerimizden bir seçki. '
        'İstediğiniz modelin görselini gönderin; dosyası varsa basıyoruz, yoksa modelliyoruz.</p>\n'
        '      <ul class="sayfa-liste reveal">\n'
        f'        <li><a href="{e["hizmet"]}">{hizmet}</a></li>\n'
        '        <li><a href="/urun/">Tüm ürün kataloğu</a></li>\n'
        '      </ul>\n    </div>\n  </section>\n')
    return h + bas + govde + son


# Ana sayfa SSS: gorunur metin ve FAQPage semasi AYNI listeden uretilir.
ANASAYFA_SSS = [
    ("Teslimat ne kadar sürer?", SURE),
    ("Şehir dışına gönderim yapıyor musunuz?",
     "Evet, Türkiye'nin her yerine güvenli kargo ile gönderim yapıyoruz. Ankara içinde elden de teslim ediyoruz."),
    ("Nasıl sipariş verebilirim?",
     "WhatsApp'tan görseli ya da fikrinizi gönderin. Modelleme bitince videosunu atıyoruz; onaylarsanız "
     "kapora alıp baskıya geçiyoruz. Ürün bitince yine video atıyor, kalan tutardan sonra gönderiyoruz."),
    # Search Console'da yapay zeka modundan "dolandirici mi gercek mi" sorusu geldi (12.2026).
    ("3dartolyemiz gerçek bir atölye mi, güvenilir mi?",
     "Evet. Ankara Yenimahalle'deki kendi atölyemizde üretiyoruz; siparişinizi gelip elden teslim "
     "alabilirsiniz. Müşteri yorumlarımız Google İşletme Profilimizde, üretim videolarımız Instagram "
     "hesabımızda (@3dartolyemiz). Kaporayı ancak modelin videosunu görüp onayladıktan sonra alıyoruz."),
    ("Fiyatlar neden sitede yazmıyor?",
     "Her ürünü kişiye özel ürettiğimiz için sabit bir fiyatımız yok; boy, detay ve boya işçiliği "
     "fiyatı belirliyor. Görseli ya da fikrinizi WhatsApp'tan gönderin, size özel fiyat teklifi verelim."),
    ("Kendi STL dosyamı bastırabilir miyim?",
     "Evet. STL, 3MF ya da OBJ dosyanızı getirirseniz doğrudan basıyoruz; dosyanız yoksa modeli biz çıkarıyoruz."),
    ("Mimari ya da ölçekli maket yapıyor musunuz?",
     "Hayır. Mimari proje maketi yapmıyoruz, ölçekli de çalışmıyoruz. Araba ve motosiklet maketlerini "
     "genelde 20 cm boyunda, plaka ve platformuyla üretiyoruz."),
    ("Taksit imkânı var mı?",
     "Hayır, taksit imkânımız yok. Ödeme kapora ve kalan tutar olarak iki parçada alınıyor."),
    ("Doğum günü etkinliği hangi yaş grubuna uygun?",
     "Boyama atölyemiz genellikle 5-12 yaş arası çocuklar için idealdir, farklı yaş gruplarına göre de "
     "uyarlayabiliyoruz."),
]
OK_OK = ('<svg class="arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
         'aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>')


def isaret_doldur(metin: str, ad: str, icerik: str) -> str:
    bas, son = f"<!-- {ad} -->", f"<!-- /{ad} -->"
    i, j = metin.index(bas) + len(bas), metin.index(son)
    return metin[:i] + "\n" + icerik + "\n" + metin[j:]


GOOGLE_YER = "ChIJnxfXv0BJ0xQRLaCK4up25iE"
AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
         "Eylül", "Ekim", "Kasım", "Aralık")
ANA_YORUM_SAYISI = 3


def tarih_tr(iso: str) -> str:
    y, a, g = (int(x) for x in iso.split("-"))
    return f"{g} {AYLAR[a - 1]} {y}"


def yorum_karti(y: dict) -> str:
    return (f'        <figure class="yorum-kart">\n'
            f'          <div class="yorum-yildiz" role="img" aria-label="5 üzerinden {y["puan"]} yıldız">'
            f'{"★" * y["puan"]}<span aria-hidden="true">{"★" * (5 - y["puan"])}</span></div>\n'
            f'          <blockquote><p>{html.escape(y["metin"])}</p></blockquote>\n'
            f'          <figcaption>{html.escape(y["ad"])} · <time datetime="{y["tarih"]}">'
            f'{tarih_tr(y["tarih"])}</time></figcaption>\n'
            f'        </figure>')


def yorumlar_html() -> str:
    """content/google-yorumlari.json (scripts/google-yorumlari.py yazar). Puan semasi
    (AggregateRating) bilerek yok: Google, isletmenin kendi sitesindeki kendi yorumlarini
    zengin sonuca almiyor."""
    veri = json.load(io.open(KOK / "content" / "google-yorumlari.json", encoding="utf-8"))
    ys = veri["yorumlar"]
    ilk, kalan = ys[:ANA_YORUM_SAYISI], ys[ANA_YORUM_SAYISI:]
    parca = [
        '      <div class="yorum-ozet reveal">\n'
        f'        <p>Google İşletme Profilimize yazılan <strong>{len(ys)} yorum</strong> '
        f'({tarih_tr(veri["alindi"])} itibarıyla). Yorumlar kısaltılmadan, yazıldığı gibi aktarılmıştır.</p>\n'
        '        <p class="yorum-dugmeler">'
        f'<a class="btn btn-secondary" href="https://search.google.com/local/reviews?placeid={GOOGLE_YER}" '
        'target="_blank" rel="noopener">Tüm yorumları Google\'da oku</a> '
        f'<a class="btn btn-primary" href="https://search.google.com/local/writereview?placeid={GOOGLE_YER}" '
        'target="_blank" rel="noopener">Google\'da yorum yaz</a></p>\n'
        '      </div>',
        '      <div class="yorum-grid">\n' + "\n".join(yorum_karti(y) for y in ilk) + '\n      </div>',
    ]
    if kalan:
        parca.append(f'      <details class="yorum-devam">\n        <summary>Diğer {len(kalan)} yorumu göster</summary>\n'
                     '        <div class="yorum-grid">\n' + "\n".join(yorum_karti(y) for y in kalan)
                     + '\n        </div>\n      </details>')
    return "\n".join(parca)


#: Ana sayfadaki sekiz is. 28.12.2026: 13 kart + 32 urunluk iki kayan serit + 34 karelik
#: galeri telefonda sayfayi 43 ekrana cikariyordu; tamami /urun/ ve /atolyemiz/ sayfalarinda.
ANA_VITRIN = ["kisiye-ozel-kopek-figuru", "renault-megane-araba-maketi", "pop-tarzi-futbolcu-figuru",
              "cub-motosiklet-maketi", "kisiye-ozel-kedi-figuru", "kosu-rotasi-3d-sehir-haritasi",
              "artopop-kendin-boya-kutusu", "toplu-anahtarlik-siparisi"]


def anasayfa_guncelle() -> None:
    """index.html'in uretilen alanlari: one cikan urunler, etiket dugmeleri, SSS, Google yorumlari,
    ve JSON-LD (LocalBusiness, FAQPage, ItemList)."""
    yol = KOK / "index.html"
    metin = io.open(yol, encoding="utf-8").read()
    one = [URUN[s] for s in ANA_VITRIN]
    katalog = (etiket_dugmeleri() + '\n      <div class="product-grid">\n'
               + "\n".join(urun_karti(u) for u in one) + '\n      </div>\n'
               f'      <p class="katalog-tumu"><a class="btn btn-secondary" href="/urun/">Tüm {len(URUNLER)} '
               'çalışmayı gör</a></p>')
    metin = isaret_doldur(metin, "KATALOG", katalog)
    sss = ('      <div class="faq reveal">\n'
           + "\n".join(f'        <details class="faq-item">\n          <summary>{q}{OK_OK}</summary>\n'
                       f'          <p>{c}</p>\n        </details>' for q, c in ANASAYFA_SSS)
           + '\n      </div>')
    metin = isaret_doldur(metin, "SSS", sss)
    metin = isaret_doldur(metin, "YORUMLAR", yorumlar_html())
    for b in reversed(list(re.finditer(r'(<script[^>]+ld\+json[^>]*>)(.*?)(</script>)', metin, re.S))):
        veri = json.loads(b.group(2))
        tur = veri.get("@type")
        if tur == "ItemList":
            veri["itemListElement"] = [{"@type": "ListItem", "position": i, "url": f"{ALAN}/urun/{u['slug']}/"}
                                       for i, u in enumerate(one, 1)]
            veri["numberOfItems"] = len(one)
        elif tur == "VideoObject":
            veri = blog.video_sema("siparis-adimlari", ALAN)
        elif tur == "FAQPage":
            veri["mainEntity"] = [{"@type": "Question", "name": q,
                                   "acceptedAnswer": {"@type": "Answer", "text": c}} for q, c in ANASAYFA_SSS]
        elif tur == "WebSite":
            veri = website_sema()
        elif tur == "LocalBusiness":
            veri["@id"] = ALAN + "/#isletme"
            veri.pop("priceRange", None)
            veri["alternateName"] = MARKA_DIGER_ADLAR
            veri["logo"] = ALAN + "/assets/img/logo.jpg"
            hizmet = {
                "Araba ve Motosiklet Maketi": (
                    "Fotoğraftan modellenen, plakası ve platformuyla elle boyanmış 20 cm araba veya "
                    "motosiklet maketi. Kişiye özel fiyat teklifi.", "/3d-baski-maket/"),
                "Kişiye Özel 3D Figür": (
                    "Kişi, aile, evcil hayvan veya karakter fotoğrafından modellenip elle boyanan figür. "
                    "Kişiye özel fiyat teklifi.", "/kisiye-ozel-3d-figur/"),
                "Eğitim ve Atölye": (
                    "3D yazıcı kullanımı, baskı ayarları, boyama teknikleri ve 3D baskıyla iş kurma "
                    "eğitimi; online ya da Ankara'da yüz yüze. Çocuklar için boyama atölyesi.",
                    "/3d-yazici-egitimi/"),
                "3D Yazıcı Tamiri": (
                    "Ankara içinde 3D yazıcı tamiri ve bakımı.", "/3d-yazici-tamiri-ankara/"),
                "3D Harita ve Koşu Rotası Maketi": (
                    "Koşu, bisiklet ya da yürüyüş rotasının işlendiği kabartma 3D şehir haritası; "
                    "kulüp adı, tarih ve figürle. Kişiye özel fiyat teklifi.", "/3d-harita-rota-maketi/"),
                "STL Dosyasından Baskı": (
                    "STL, 3MF ya da OBJ dosyasından baskı; dosya yoksa modelleme.", "/stl-dosyasi-bastirma/"),
            }
            mevcut = {o["itemOffered"]["name"]: o for o in veri["hasOfferCatalog"]["itemListElement"]}
            for ad, (aciklama, yol_) in hizmet.items():
                o = mevcut.get(ad) or {"@type": "Offer", "itemOffered": {
                    "@type": "Service", "name": ad, "areaServed": {"@type": "City", "name": "Ankara"}}}
                o["itemOffered"]["description"] = aciklama
                o["itemOffered"]["url"] = ALAN + yol_
                if ad not in mevcut:
                    veri["hasOfferCatalog"]["itemListElement"].append(o)
            for k in ("3D yazıcı eğitimi", "3D yazıcı tamiri", "STL dosyası baskısı", "3D kabartma harita",
                      "koşu rotası haritası", "anahtarlık",
                      "pasta süsü", "evcil hayvan figürü"):
                if k not in veri["knowsAbout"]:
                    veri["knowsAbout"].append(k)
        else:
            continue
        metin = metin[:b.start(2)] + "\n" + json.dumps(veri, ensure_ascii=False, indent=2) + "\n  " + metin[b.end(2):]
    if '"@type": "WebSite"' not in metin:
        # Ilk calismada eklenir, sonra yukaridaki dongu gunceller. Yalniz ana sayfada durur:
        # head_yap alt sayfalara ana sayfanin semalarini tasimaz.
        blok = ('<script type="application/ld+json">\n' + json.dumps(website_sema(), ensure_ascii=False, indent=2)
                + "\n  </script>\n")
        metin = metin.replace('<script type="application/ld+json">', blok + '<script type="application/ld+json">', 1)
    io.open(yol, "w", encoding="utf-8").write(metin)


# Arama sonucundaki site adi ve AI asistanlarinin markayi tek varlik olarak tanimasi icin.
# Hepsi sitede/hesaplarda gercekten kullanilan adlar: logo "3D ARTÖLYEMİZ", alan adi artolyemiz.com.
MARKA_DIGER_ADLAR = ["3D Artölyemiz", "Artölyemiz", "artolyemiz.com"]


def website_sema() -> dict:
    """Google site adi (site names) icin WebSite; yalniz ana sayfada."""
    return {"@context": "https://schema.org", "@type": "WebSite", "@id": ALAN + "/#site",
            "name": "3dartolyemiz", "alternateName": MARKA_DIGER_ADLAR, "url": ALAN + "/",
            "inLanguage": "tr-TR", "publisher": {"@id": ALAN + "/#isletme"}}


def nginx_yonlendirmeleri() -> int:
    """Eski WooCommerce adreslerini urunun kendi sayfasina 301'ler (urunler.json 'eski').
    Eslesmeyenler nginx.conf'taki genel /magaza/ -> /urun/ kuralina duser."""
    yol = KOK / "nginx.conf"
    metin = io.open(yol, encoding="utf-8").read()
    satirlar = [f"    location = {e} {{ return 301 /urun/{u['slug']}/; }}"
                for u in URUNLER for e in u["eski"]]
    bas, son = "    # URUN-YONLENDIRMELERI (scripts/sayfa-uret.py uretir, elle duzenleme)", "    # /URUN-YONLENDIRMELERI"
    if bas not in metin:
        a = "    location ^~ /magaza/oyun-oyuncu/anahtarlik/"
        metin = metin.replace(a, bas + "\n" + son + "\n" + a, 1)
    i, j = metin.index(bas) + len(bas), metin.index(son)
    metin = metin[:i] + "\n" + "\n".join(satirlar) + "\n" + metin[j:]
    io.open(yol, "w", encoding="utf-8").write(metin)
    return len(satirlar)


def gizlilik_sayfasi() -> str:
    """KVKK aydinlatma ve gizlilik metni.

    Icerik OLCUME dayali (21.09.2026): sitede form yok, cerez kullanilmiyor,
    ucuncu taraf betik yok. Metin yalnizca bunu soyluyor; saklama suresi gibi
    bilinmeyen hicbir sey yazilmiyor. Iletisim WhatsApp uzerinden yurudugu
    icin o kanaldaki veri ayrica anlatiliyor.
    """
    url = f"{ALAN}/gizlilik/"
    baslik = "Gizlilik ve KVKK Aydınlatma Metni | 3dartolyemiz"
    aciklama = ("3dartolyemiz sitesi hangi verileri işler: sitede form ve çerez "
                "yok; iletişim WhatsApp üzerinden yürür.")
    h = head_yap(baslik, aciklama, url, og_baslik="Gizlilik ve KVKK")

    govde = """<main id="main">
  <section class="hero hero--sayfa">
    <div class="container">
      <nav class="kirinti" aria-label="Konum"><a href="/">Ana sayfa</a> <span>/</span> <span>Gizlilik ve KVKK</span></nav>
      <h1>Gizlilik ve KVKK aydınlatma metni</h1>
      <p class="lead">Bu sitede hangi verilerin işlendiği aşağıda açıkça yazılıdır.</p>
    </div>
  </section>

  <section>
    <div class="container">
      <div class="sayfa-metin">
        <h2>Sitede veri toplanmıyor</h2>
        <p>artolyemiz.com statik bir tanıtım sitesidir. Sitede <strong>form yoktur</strong>,
           üyelik alınmaz ve ziyaretiniz sırasında <strong>çerez kullanılmaz</strong>.
           Sayfalarda üçüncü taraf ölçümleme veya reklam betiği çalışmaz; yüklenen
           bütün dosyalar sitenin kendi alan adından gelir.</p>

        <h2>Harita</h2>
        <p>Ana sayfadaki Google Haritalar kutusu yalnızca <strong>"Haritayı göster"</strong>
           düğmesine bastığınızda yüklenir. Düğmeye basmadığınız sürece Google'a bağlantı
           kurulmaz. Bastığınızda harita Google'dan gelir ve Google kendi çerezlerini
           kullanabilir; bu kısım Google'ın gizlilik koşullarına tabidir.</p>

        <h2>Sunucu kayıtları</h2>
        <p>Her web sitesinde olduğu gibi, sayfayı açtığınızda sunucu tarafında teknik
           kayıt (IP adresi, tarih, istenen adres, tarayıcı bilgisi) oluşur. Bu kayıtlar
           sitenin çalışmasını sürdürmek ve kötüye kullanımı engellemek için tutulur;
           pazarlama amacıyla kullanılmaz ve üçüncü kişilerle paylaşılmaz.</p>

        <h2>WhatsApp üzerinden iletişim</h2>
        <p>Sipariş ve fiyat görüşmeleri WhatsApp üzerinden yürür. Bize yazdığınızda
           ilettiğiniz bilgiler (adınız, telefon numaranız, gönderdiğiniz görseller ve
           sipariş ayrıntıları) yalnızca talebinizi karşılamak için kullanılır. Bu
           yazışma WhatsApp'ın kendi altyapısında gerçekleşir ve WhatsApp'ın kendi
           gizlilik koşullarına tabidir.</p>

        <h2>Haklarınız</h2>
        <p>6698 sayılı Kişisel Verilerin Korunması Kanunu kapsamında; işlenen
           verileriniz hakkında bilgi talep etme, düzeltilmesini veya silinmesini
           isteme haklarınız vardır. Bu talepleriniz için sayfanın altındaki
           iletişim kanalından bize ulaşabilirsiniz.</p>

        <h2>Değişiklikler</h2>
        <p>Sitede çerez kullanımı, form ya da reklam gibi bir değişiklik olursa bu
           metin güncellenir.</p>
      </div>
    </div>
  </section>

  <section class="section--alt">
    <div class="container">
      <div class="section-head reveal"><h2>Devamı</h2></div>
      <ul class="sayfa-liste reveal">
        <li><a href="/urun/">Tüm ürün kataloğu ve fiyatlar</a></li>
        <li><a href="/ankara-3d-baski/">Ankara'da 3D baskı hizmeti</a></li>
      </ul>
    </div>
  </section>
"""
    return h + bas + govde + son


# --------------------------------------------------------------------- yaz

uretilen = []
for s in SAYFALAR:
    hedef = KOK / s["slug"]
    hedef.mkdir(exist_ok=True)
    icerik = head_uret(s) + bas + govde_uret(s) + son
    io.open(hedef / "index.html", "w", encoding="utf-8").write(icerik)
    uretilen.append(s["slug"])
    print(f"  yazildi: /{s['slug']}/  ({len(icerik)} bayt)")

(KOK / "gizlilik").mkdir(exist_ok=True)
io.open(KOK / "gizlilik" / "index.html", "w", encoding="utf-8").write(gizlilik_sayfasi())
print("  yazildi: /gizlilik/")

for u in URUNLER:
    hedef = KOK / "urun" / u["slug"]
    hedef.mkdir(parents=True, exist_ok=True)
    io.open(hedef / "index.html", "w", encoding="utf-8").write(urun_sayfasi(u))
(KOK / "urun").mkdir(exist_ok=True)
io.open(KOK / "urun" / "index.html", "w", encoding="utf-8").write(urun_dizini(URUNLER))
io.open(KOK / "urun" / "arama.json", "w", encoding="utf-8", newline="\n").write(json.dumps(
    [[u["ad"], u["slug"], u["kart_gorsel"], u["kategori"], " ".join(ETIKET[e]["ad"] for e in u["etiketler"])]
     for u in URUNLER], ensure_ascii=False, separators=(",", ":")))
print(f"  {len(URUNLER)} urun sayfasi + /urun/ liste sayfasi uretildi")
for e in ETIKETLER:
    if not etiket_urunleri(e["slug"]):
        raise SystemExit(f"Etiket bos: {e['slug']}")
    hedef = KOK / "etiket" / e["slug"]
    hedef.mkdir(parents=True, exist_ok=True)
    io.open(hedef / "index.html", "w", encoding="utf-8").write(etiket_sayfasi(e))
print(f"  {len(ETIKETLER)} etiket sayfasi uretildi")
anasayfa_guncelle()
print("  ana sayfa: one cikanlar, etiketler, SSS, yorumlar, JSON-LD guncellendi")
print(f"  nginx.conf: {nginx_yonlendirmeleri()} eski magaza adresi urun sayfasina yonlendirildi")

# blog ve atolye (scripts/blog.py)
BAGLAM = {"ALAN": ALAN, "TEL": TEL, "URUN": URUN, "SURE": SURE, "SUREC": SUREC,
          "head_yap": head_yap, "bas": bas, "son": son}
blog.hazirla(BAGLAM)
for y in blog.YAZILAR:
    hedef = KOK / "blog" / y["slug"]
    hedef.mkdir(parents=True, exist_ok=True)
    io.open(hedef / "index.html", "w", encoding="utf-8").write(blog.yazi_sayfasi(y, BAGLAM))
io.open(KOK / "blog" / "index.html", "w", encoding="utf-8").write(blog.blog_dizini(BAGLAM))
io.open(KOK / "blog" / "rss.xml", "w", encoding="utf-8").write(blog.rss(BAGLAM))
(KOK / "atolyemiz").mkdir(exist_ok=True)
io.open(KOK / "atolyemiz" / "index.html", "w", encoding="utf-8").write(blog.atolye_sayfasi(BAGLAM))
ana = io.open(KOK / "index.html", encoding="utf-8").read()
ana = isaret_doldur(ana, "BLOG", '      <div class="blog-grid">\n'
                    + "\n".join(blog.yazi_karti(y) for y in blog.YAZILAR[:3]) + "\n      </div>")


ana = isaret_doldur(ana, "SIPARIS_VIDEO", "        " + blog.video_html("siparis-adimlari"))
io.open(KOK / "index.html", "w", encoding="utf-8").write(ana)
print(f"  {len(blog.YAZILAR)} blog yazisi + /blog/ + /atolyemiz/ uretildi")

# sitemap
girdiler = [f"  <url>\n    <loc>{ALAN}/</loc>\n    <changefreq>monthly</changefreq>\n    <priority>1.0</priority>\n  </url>"]
girdiler += [f"  <url>\n    <loc>{ALAN}/{sl}/</loc>\n    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n  </url>"
             for sl in uretilen]
girdiler.append(f"  <url>\n    <loc>{ALAN}/gizlilik/</loc>\n    <changefreq>yearly</changefreq>\n    <priority>0.2</priority>\n  </url>")
girdiler.append(f"  <url>\n    <loc>{ALAN}/atolyemiz/</loc>\n    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>")
girdiler.append(f"  <url>\n    <loc>{ALAN}/blog/</loc>\n    <changefreq>weekly</changefreq>\n    <priority>0.7</priority>\n  </url>")
girdiler += [f"  <url>\n    <loc>{ALAN}/blog/{y['slug']}/</loc>\n    <lastmod>{y.get('guncelleme', y['tarih'])}</lastmod>\n    <priority>0.7</priority>\n  </url>"
             for y in blog.YAZILAR]
girdiler.append(f"  <url>\n    <loc>{ALAN}/urun/</loc>\n    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>")
girdiler += [f"  <url>\n    <loc>{ALAN}/etiket/{e['slug']}/</loc>\n    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>"
             for e in ETIKETLER]
girdiler += [f"  <url>\n    <loc>{ALAN}/urun/{u['slug']}/</loc>\n    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>"
             for u in URUNLER]
io.open(KOK / "sitemap.xml", "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "\n".join(girdiler) + "\n</urlset>\n")
print(f"  sitemap.xml: {len(girdiler)} adres")


def llms_uret() -> str:
    """llms.txt: yapay zeka asistanlarinin (GEO) okudugu ozet. Elle yazilmaz;
    fiyat ve sayfa listesi sitenin kendi kaynagindan uretilir ki sayfalarla
    celismesin. Burada yazan her olgu sitede gorunur."""
    s = {x["slug"]: x for x in SAYFALAR}
    satir = [
        "# 3dartolyemiz — Ankara'da 3D baskı atölyesi (artolyemiz.com)",
        "",
        "Ankara Yenimahalle'de kendi atölyesinde 3D baskı yapan küçük işletme: fotoğraftan "
        "kişiye özel figür, araba ve motosiklet maketi, evcil hayvan figürü, anahtarlık ve "
        "toplu anahtarlık, pasta süsü, kendin boya setleri, ev dekoru, 3D modelleme, STL "
        "dosyasından baskı, 3D yazıcı eğitimi, Ankara içi 3D yazıcı tamiri ve çocuklar için "
        "boyama atölyesi. Ürünler siparişe göre üretilir; Ankara içi elden teslim, Türkiye "
        "geneli kargo. " + SURE,
        "",
        "## İletişim ve konum",
        "- Adres: Mehmet Akif Ersoy Mahallesi 266. Cad No:4, Yenimahalle, Ankara",
        "- Telefon / WhatsApp: 0544 188 57 44",
        "- Instagram: https://www.instagram.com/3dartolyemiz/",
        "",
        "## Hizmetler",
    ]
    for sl, x in s.items():
        satir.append(f"- [{x['h1']}]({ALAN}/{sl}/): {x['desc']}")
    satir += ["", "## Fiyat",
              "Ürün fiyatı sitede yazmaz: " + TEKLIF + " Fiyatı boy, detay ve boya işçiliği "
              "belirler; teklif WhatsApp'tan görsel ya da fikir gönderilerek alınır.",
              "- STL dosyasından baskı: gram başına fiyat değişken (malzeme, kalite, zorluk); "
              "dosya görülerek teklif verilir, boyama ayrıca",
              "- 3D yazıcı eğitimi: saatlik ücret değişken (konu, süre, kişi sayısı); teklif verilir",
              "",
              "## Kategoriler",
              *[f"- [{e['ad']}]({ALAN}/etiket/{e['slug']}/)" for e in ETIKETLER],
              "",
              "## Sipariş süreci",
              *[f"- {x}" for x in SUREC],
              "- Taksit yok; ödeme kapora ve kalan tutar olarak iki parça.",
              "",
              f"## Ürün kataloğu ({len(URUNLER)} çalışma)",
              f"- Liste: {ALAN}/urun/"]
    satir += [f"- [{u['ad']}]({ALAN}/urun/{u['slug']}/): {u['aciklama']}" for u in URUNLER]
    satir += ["", "## Atölye ve blog",
              f"- [Atölyemiz: yazıcılarımız ve üretimden videolar]({ALAN}/atolyemiz/)",
              f"- [Blog: 3D baskı rehberleri]({ALAN}/blog/)"]
    satir += [f"- [{y['h1']}]({ALAN}/blog/{y['slug']}/): {y['aciklama']}" for y in blog.YAZILAR]
    satir += ["", "## Sık sorulanlar"]
    for x in SAYFALAR:
        for q, c in x.get("sss", []):
            satir.append(f"- {q} {c}")
    satir += ["", "## Notlar",
              "- Malzeme işin gereğine göre seçilir: ince detayda SLA reçine, dekor/hediyelik/maketin "
              "çoğunda PLA, dayanımda PETG, esnek parçada TPU.",
              "- Mimari proje maketi yapılmaz, ölçekli çalışılmaz; araç maketleri genelde 20 cm.",
              "- Ana sayfadaki sayılar (9.000+ basılan parça, 790+ müşteri, 410+ modelleme, 340+ figür) "
              "yaklaşıktır: Instagram mesajlarından ölçülen siparişlerin, telefonla alınan işler için "
              "işletme sahibinin beyanıyla iki katı.",
              "- Ana sayfadaki müşteri yorumları Google İşletme Profili'nden (Google Takeout) "
              "olduğu gibi alınır; yorumcu adı kısaltılır, işletme sahibinin kendi yorumu gösterilmez. "
              "Google profili: https://maps.google.com/?cid=2442770599090233389", ""]
    return "\n".join(satir)


io.open(KOK / "llms.txt", "w", encoding="utf-8").write(llms_uret())
print("  llms.txt yazildi")
print(f"{len(uretilen)} hizmet sayfasi + {len(URUNLER)} urun sayfasi uretildi.")

# CSS/JS adresi icerikten damgalanir: dosyalar 30 gun onbellekte, elle surum unutuluyordu.
SURUM = {a: hashlib.sha1((KOK / a).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:10]
         for a in ("assets/css/style.css", "assets/js/main.js")}

# Bağlam her sayfanın statik HTML'ine yazılır; mobil, masaüstü ve JS kapalıyken aynı hedef.
for sayfa in [KOK / "index.html"] + [KOK / sl / "index.html" for sl in uretilen] + list((KOK / "urun").rglob("index.html")) + list((KOK / "etiket").rglob("index.html")) + list((KOK / "blog").rglob("index.html")) + [KOK / "atolyemiz/index.html", KOK / "gizlilik/index.html"]:
    metin = sayfa.read_text(encoding="utf-8")
    url = re.search(r'<link rel="canonical" href="([^"]+)"', metin).group(1)
    konu = re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', metin, re.S).group(1)).strip()
    if sayfa == KOK / "index.html":
        konu = "3D baskı siparişi"
    metin = re.sub(r'(assets/(?:css/style\.css|js/main\.js))\?v=[\w]+', lambda m: f"{m.group(1)}?v={SURUM[m.group(1)]}", metin)
    sayfa.write_text(baglantilari_hazirla(metin, url, konu), encoding="utf-8")
print("  WhatsApp bağlantıları: sayfa konusu + kalıcı sayfa adresi")

# En sonda: lastmod sayfalarin SON hâlinden hesaplanir (WhatsApp bağlantıları dahil).
import sayfa_tarihleri  # noqa: E402
print(f"  sitemap lastmod: {sayfa_tarihleri.sitemap_guncelle()} adreste tarih degisti")
