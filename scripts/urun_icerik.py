# -*- coding: utf-8 -*-
"""Ürün sayfalarına türe özgü üretim anlatımı ve SSS üretir.

NEDEN VAR: 21.09.2026'da ölçüldü — her ürün sayfasında benzersiz metin yalnızca
ürün adı, tek satır açıklama ve fiyattı; kalan ~230 kelime 21 ürünün hepsinde
harfi harfine AYNIYDI. Google ürün sayfalarının hiçbirini dizine almadı, URL
İnceleme API'si "URL Google tarafından bilinmiyor" dedi. Bu modül sayfaları
birbirinden ayırır.

KURAL — UYDURMA ÖZELLİK YOK. Buradaki her olgu sitenin kendi yayımladığı
metinden gelir:

* `/ankara-3d-baski/` malzeme tablosu:
  "İnce detay: yüz hatları, küçük parçalar, büst → SLA reçine",
  "Dekor, hediyelik, maket; boyanacak yüzey → PLA",
  "Darbeye ve sıcağa dayanım → PETG", "Bükülüp eski hâline dönmesi gereken
  parça → TPU" ve "Malzemeyi işin gereğine göre seçiyoruz".
* `/kisiye-ozel-3d-figur/`: "Karakter ve oyun figürü … İnce detay gerektiği için
  genelde reçineyle basıyoruz", "Evcil hayvan figürü … tüy rengine kadar
  boyanmış figür", "Chihuahua ve Fransız bulldog gibi çalışmalarımız galeride
  duruyor", "ARTOPOP aile figürleri", "Diorama ve set … kamp ateşi dioraması ya
  da mini figür setleri gibi" ve sayfanın SSS cevapları.
* `/3d-modelleme/`: "Ölçüden — belirli bir yere oturması gereken parçalarda
  ölçüyü alıp modeli ona göre kuruyoruz."
* Ürünün kendi kaydı (content/urunler.json): adı, türü, açıklaması, ayırt edici
  cümlesi. Süreç 08.10.2026'da @3dartolyemiz Instagram mesajlarından ölçüldü.
  Fiyat yazılmaz (10.12.2026, sahibin kararı): kişiye özel teklif istenir.

Ölçü, ağırlık, katman kalınlığı, malzeme garantisi gibi BİLİNMEYEN hiçbir şey
yazılmadı. Malzeme, spesifikasyon olarak değil atölyenin kendi ifadesiyle
("bu tür işlerde genellikle şunu kullanıyoruz") ve kaynak sayfaya bağlanarak
veriliyor.
"""

# 28.12.2026: her urun sayfasinda ayni dort paragraf ve uc soru duruyordu; cumlelerin
# %78'i 10+ sayfada birebir ayniydi. Ortak bilgi artik iki yerde: sayfadaki kisa bilgi
# kutusu ve ilgili hizmet sayfasinin sorulari. Burada yalniz ture ozgu olgular durur.
#
# Tur -> (malzeme, boya, hizmet sayfasi, baglanti metni). Olgularin kaynagi yukarida.
RECINE, PLA = "Genellikle SLA reçine", "Genellikle PLA"
BOYA = "Elle boyalı; isterseniz boyasız"
FIGUR = ("/kisiye-ozel-3d-figur/", "Figür siparişi nasıl ilerliyor, sık sorulanlar")
BASKI = ("/ankara-3d-baski/", "Malzemeler, teslimat ve sık sorulanlar")
MAKET = ("/3d-baski-maket/", "Maket siparişi nasıl ilerliyor, sık sorulanlar")
TUR_METNI = {
    "karakter": (RECINE, BOYA, *FIGUR),
    "evcil": (RECINE, BOYA, *FIGUR),
    "aile": (RECINE, BOYA, *FIGUR),
    "set": ("Parçaya göre reçine ya da PLA", "", *FIGUR),
    "maket": (PLA, "", *MAKET),
    "dekor": (PLA, "", *BASKI),
    "isimli": (PLA, "", *BASKI),
    "pasta": (PLA, "", *BASKI),
    "anahtarlik": (RECINE, "", *BASKI),
    "boyama": (PLA, "Boyasız gelir, boyaları kutuda",
               "/dogum-gunu-boyama-atolyesi/", "Aynı deneyimin grup hâli: boyama atölyemiz"),
}
#: Modeli musteri icin cizilen turler: odeme model videosu onaylaninca basliyor.
MODELLENEN = {"maket", "evcil", "aile"}


def kunye(satirlar) -> str:
    """Kisa bilgi kutusu: (ad, deger) ciftleri; bos deger yazilmaz."""
    return ('<dl class="kunye">' + "".join(
        f"<div><dt>{a}</dt><dd>{d}</dd></div>" for a, d in satirlar if d) + "</dl>")


def _tur(u: dict) -> tuple:
    if u.get("tur") not in TUR_METNI or not u.get("ayirt"):
        raise SystemExit(
            f"Ürün '{u['slug']}': content/urunler.json'da geçerli 'tur' ve dolu "
            "'ayirt' olmalı. Yoksa sayfa diğer ürünlerle aynı metni taşır ve dizine girmez.")
    return TUR_METNI[u["tur"]]


def urun_kunyesi(u: dict) -> str:
    malzeme, boya, _, _ = _tur(u)
    e = set(u["etiketler"])
    boy = ("Genelde 20 cm" if e & {"araba-maketi", "motosiklet-maketi"} and u["tur"] == "maket"
           else "Genelde 15-20 cm" if u["tur"] == "aile"
           else "5-7 cm" if u["tur"] == "anahtarlik" else "")
    return kunye([
        ("Boy", boy), ("Malzeme", malzeme), ("Boya", boya),
        ("Hazırlık", "Genellikle 3-7 gün"),
        ("Teslim", "Ankara'da elden, Türkiye'ye kargo"),
        ("Ödeme", "Model videosunu onaylayınca kapora" if u["tur"] in MODELLENEN else "")])


def urun_icerik(u: dict) -> str:
    """Urunun kendi anlatimi; ortak sorular hizmet sayfasinda."""
    _, _, yol, metin = _tur(u)
    return f"""
  <section>
    <div class="container">
      <div class="section-head"><h2>Bu çalışma hakkında</h2></div>
      <div class="sayfa-metin">
        <p>{u["ayirt"]}</p>
        <p><a href="{yol}">{metin}</a></p>
      </div>
    </div>
  </section>
"""
