"""sitemap.xml'e her adres icin dogru <lastmod> yazar.

Neden: Google ve Bing lastmod'u ancak tutarli ve dogruysa kullanir; AI aramalari
da tazeligi buradan okur. 10.12.2026'da 150 sayfa degistigi hâlde site haritasinda
193 adresin 182'sinde lastmod yoktu, kalan 11'i 08.10.2026'da kalmisti.

Nasil: sayfanin ANLAMLI kismi (title, meta description, JSON-LD ve <main>) ozetlenir.
Ozet content/sayfa-tarihleri.json'daki kayittan farkliysa tarih bugun olur. Menu,
footer, CSS surumu gibi tum sayfalarda ortak kabuk degisiklikleri tarihi oynatmaz;
ayni icerikle ikinci uretim hicbir dosyayi degistirmez.

Kullanim:
  sayfa-uret.py sonunda otomatik calisir.
  python scripts/sayfa_tarihleri.py --tohumla   # kaydi git gecmisinden bir kez olusturur
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
ALAN = "https://artolyemiz.com"
KAYIT = KOK / "content" / "sayfa-tarihleri.json"
TR = timezone(timedelta(hours=3))  # Turkiye sabit UTC+3


def dosya(url: str) -> Path:
    yol = url[len(ALAN):].strip("/")
    return KOK / yol / "index.html" if yol else KOK / "index.html"


def ozet(metin: str) -> str:
    parca = re.findall(r"<title>.*?</title>", metin, re.S)
    parca += re.findall(r'<meta name="description" content="[^"]*">', metin)
    parca += re.findall(r'<script type="application/ld\+json">.*?</script>', metin, re.S)
    parca += re.findall(r"<main\b.*?</main>", metin, re.S)
    return hashlib.sha256("\n".join(parca).encode("utf-8")).hexdigest()[:16]


def _adresler(sm: str) -> list[str]:
    return re.findall(r"<loc>([^<]+)</loc>", sm)


def sitemap_guncelle(bugun: str | None = None) -> int:
    """Kaydi gunceller, sitemap'e lastmod yazar; degisen adres sayisini dondurur."""
    bugun = bugun or datetime.now(TR).date().isoformat()
    kayit = json.loads(KAYIT.read_text(encoding="utf-8")) if KAYIT.exists() else {}
    sm_yol = KOK / "sitemap.xml"
    sm = sm_yol.read_text(encoding="utf-8")
    degisen = 0
    yeni = {}
    for url in _adresler(sm):
        o = ozet(dosya(url).read_text(encoding="utf-8"))
        eski = kayit.get(url)
        if not eski or eski["ozet"] != o:
            eski = {"ozet": o, "tarih": bugun}
            degisen += 1
        yeni[url] = eski

    def yaz(m: re.Match) -> str:
        blok = m.group(0)
        url = re.search(r"<loc>([^<]+)</loc>", blok).group(1)
        # blog yazisinin editoryal tarihi (guncelleme) daha yeniyse o kalir
        mevcut = re.search(r"<lastmod>([^<]+)</lastmod>", blok)
        tarih = max(yeni[url]["tarih"], mevcut.group(1)) if mevcut else yeni[url]["tarih"]
        blok = re.sub(r"\s*<lastmod>[^<]*</lastmod>", "", blok)
        return blok.replace("</loc>", f"</loc>\n    <lastmod>{tarih}</lastmod>", 1)

    sm_yol.write_text(re.sub(r"<url>.*?</url>", yaz, sm, flags=re.S), encoding="utf-8")
    KAYIT.write_text(json.dumps(dict(sorted(yeni.items())), ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    return degisen


def tohumla() -> None:
    """Kayit yoksa: her sayfanin tarihi, dosyasinin git'te son degistigi gun."""
    sm = (KOK / "sitemap.xml").read_text(encoding="utf-8")
    kayit = {}
    for url in _adresler(sm):
        d = dosya(url)
        cikti = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(d.relative_to(KOK))],
                               cwd=KOK, capture_output=True, text=True, check=True).stdout.strip()
        kayit[url] = {"ozet": ozet(d.read_text(encoding="utf-8")),
                      "tarih": cikti or datetime.now(TR).date().isoformat()}
    KAYIT.write_text(json.dumps(dict(sorted(kayit.items())), ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    print(f"  {len(kayit)} adres git gecmisinden tarihlendi -> {KAYIT.relative_to(KOK)}")


if __name__ == "__main__":
    if "--tohumla" in sys.argv:
        tohumla()
    print(f"  sitemap lastmod: {sitemap_guncelle()} adreste tarih degisti")
