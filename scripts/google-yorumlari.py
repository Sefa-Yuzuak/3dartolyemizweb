"""Google Isletme Profili yorumlarini Takeout arsivinden content/google-yorumlari.json'a yazar.

Kullanim:  python scripts/google-yorumlari.py <takeout-....zip>
Takeout'ta yalniz "Google Isletme Profili" secilir. Arsiv birden fazla parcaya
bolunduyse yorumlarin bulundugu parca verilir. Sonra: python scripts/sayfa-uret.py

- Isletme, data.json'daki websiteUri ile bulunur (hesapta baska isletmeler de var).
- Google'in ekledigi "(Translated by Google) ..." cevirisi atilir, ozgun metin kalir.
- Yorumcu adi kisaltilir ("Ayse Kaya" -> "Ayse K."); ham ad dosyaya yazilmaz.
- HARIC: isletme sahibinin kendi yorumu musteri yorumu olarak gosterilmez.
"""
import io
import json
import sys
import zipfile
from pathlib import Path, PurePosixPath

KOK = Path(__file__).resolve().parent.parent
HEDEF = KOK / "content" / "google-yorumlari.json"
SITE = "artolyemiz.com"
PUAN = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5}
HARIC = {"Ci9DQUlRQUNvZENodHljRjlvT2pCR1RIUnJSRkZQV2w5UE1qZEZXVkY0VFhSR1RuYxAB"}
BUYUK = str.maketrans("iı", "İI")


def kisa_ad(ad: str) -> str:
    parca = ad.split()
    if len(parca) < 2:
        return ad.strip()
    return f"{parca[0]} {parca[-1][0].translate(BUYUK).upper()}."


def ozgun_metin(metin: str) -> str:
    if "(Original)" in metin:
        metin = metin.split("(Original)", 1)[1]
    return metin.split("(Translated by Google)", 1)[0].strip()


def main(zip_yolu: str) -> None:
    with zipfile.ZipFile(zip_yolu) as z:
        dosyalar = {}
        for ad in z.namelist():
            p = PurePosixPath(ad)
            konum = next((x for x in p.parts if x.startswith("location-")), None)
            if konum and p.suffix == ".json":
                dosyalar.setdefault(konum, []).append(ad)
        konum = next(k for k, ds in dosyalar.items()
                     for d in ds if d.endswith("/data.json")
                     and SITE in json.loads(z.read(d).decode("utf-8-sig")).get("websiteUri", ""))
        ham = [r for d in dosyalar[konum] if PurePosixPath(d).name.startswith("reviews")
               for r in json.loads(z.read(d).decode("utf-8-sig"))["reviews"]]
        alindi = max(z.getinfo(d).date_time for d in dosyalar[konum])

    tekil = {r["name"]: r for r in ham}
    yorumlar = [{
        "tarih": r["createTime"][:10],
        "puan": PUAN[r["starRating"]],
        "ad": kisa_ad(r["reviewer"]["displayName"]),
        "metin": ozgun_metin(r.get("comment", "")),
    } for k, r in tekil.items() if k.rsplit("/", 1)[-1] not in HARIC and r.get("comment")]
    yorumlar.sort(key=lambda y: y["tarih"], reverse=True)
    veri = {"alindi": "%04d-%02d-%02d" % alindi[:3], "yorumlar": yorumlar}
    io.open(HEDEF, "w", encoding="utf-8").write(json.dumps(veri, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(yorumlar)} yorum yazildi ({len(tekil) - len(yorumlar)} haric) -> {HEDEF.relative_to(KOK)}")


if __name__ == "__main__":
    main(sys.argv[1])
