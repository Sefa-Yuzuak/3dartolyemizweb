"""Yeni calisma fotograflarini siteye ekler.

Kullanim:  python scripts/foto-ekle.py [klasor]      (varsayilan: yeni-fotograflar/)
Sonra:     python scripts/sayfa-uret.py

Klasordeki HER ALT KLASOR bir urundur:

* Alt klasorun adi mevcut bir urunun adi ya da slug'iysa, fotograflar o urunun
  sayfasindaki "Bu calismaya yakindan bakin" seridine eklenir.
* Degilse YENI URUN acilir. bilgi.txt zorunludur (bkz. yeni-fotograflar/NASIL.txt).
  Ada gore ilk fotograf ana gorsel olur (3:4 kirpilir), kalanlar seride gider.

Fotograflarin konum (GPS) dahil tum EXIF bilgisi silinir; yonu EXIF'e gore
duzeltilir. Once HEPSI denetlenir: tek bir hata varsa hicbir dosya yazilmaz.
Islenen klasor yeni-fotograflar/_islendi/<tarih>/ altina tasinir (silinmez).
"""
import datetime
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageOps

KOK = Path(__file__).resolve().parents[1]
URUNLER = KOK / "content" / "urunler.json"
ETIKETLER = KOK / "content" / "etiketler.json"
SECIMLER = KOK / "content" / "gorsel-secimleri.json"
URUN_IMG = KOK / "assets" / "img" / "urun"
SERIT_IMG = KOK / "assets" / "img" / "secimler"
UZANTI = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}

# urun_icerik.TUR_METNI anahtarlari -> sayfada gorunen kategori
TUR_KATEGORI = {"karakter": "Figür", "evcil": "Figür", "aile": "Figür", "set": "Figür",
                "maket": "Maket", "anahtarlik": "Anahtarlık", "dekor": "Ev & Dekor",
                "pasta": "Pasta Süsü", "boyama": "Boyama Seti", "isimli": "Hediyelik"}
ZORUNLU = ("tur", "etiketler", "aciklama", "ayirt")


def slugla(metin: str) -> str:
    m = metin.replace("İ", "i").replace("I", "ı").lower()
    m = m.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
    return "-".join("".join(c if c.isascii() and c.isalnum() else " " for c in m).split())


def bilgi_oku(yol: Path) -> dict:
    """'anahtar: deger' satirlari; # ile baslayan satir yorumdur."""
    d = {}
    if yol.is_file():
        for satir in yol.read_text(encoding="utf-8-sig").splitlines():
            if satir.strip() and not satir.lstrip().startswith("#") and ":" in satir:
                k, v = satir.split(":", 1)
                d[k.strip()] = v.strip()
    return d


def ac(yol: Path) -> Image.Image:
    if yol.suffix.lower() in (".heic", ".heif"):
        try:
            import pillow_heif
        except ImportError:
            raise ValueError(f"{yol.name}: HEIC okunamıyor; fotoğrafı JPG olarak gönderin")
        pillow_heif.register_heif_opener()
    im = ImageOps.exif_transpose(Image.open(yol))
    return im.convert("RGB")


def webp(im: Image.Image, hedef: Path) -> None:
    hedef.parent.mkdir(parents=True, exist_ok=True)
    im.save(hedef, "WEBP", quality=80, method=6)  # exif verilmedigi icin yazilmaz


def plan_cikar(klasor: Path, urunler: list, etiketler: set, secim: dict) -> dict:
    fotolar = sorted(p for p in klasor.iterdir() if p.suffix.lower() in UZANTI)
    if not fotolar:
        raise ValueError("fotoğraf yok")
    bilgi = bilgi_oku(klasor / "bilgi.txt")
    ada_gore = {u["ad"].casefold(): u for u in urunler}
    slug_gore = {u["slug"]: u for u in urunler}
    mevcut = ada_gore.get(klasor.name.casefold()) or slug_gore.get(klasor.name)
    if mevcut:
        return {"tur": "mevcut", "urun": mevcut, "ana": None, "serit": fotolar, "bilgi": bilgi}
    eksik = [k for k in ZORUNLU if not bilgi.get(k)]
    if eksik:
        raise ValueError("yeni ürün; bilgi.txt içinde eksik: " + ", ".join(eksik))
    if bilgi["tur"] not in TUR_KATEGORI:
        raise ValueError(f"tur '{bilgi['tur']}' geçersiz; şunlardan biri: {', '.join(TUR_KATEGORI)}")
    etk = [e.strip() for e in bilgi["etiketler"].split(",") if e.strip()]
    yok = [e for e in etk if e not in etiketler]
    if yok:
        raise ValueError("bilinmeyen etiket: " + ", ".join(yok))
    slug = bilgi.get("slug") or slugla(klasor.name)
    if slug in slug_gore or slug in secim["fotograflar"]:
        raise ValueError(f"'{slug}' adresi zaten kullanılıyor; bilgi.txt'ye başka bir slug yazın")
    urun = {"slug": slug, "ad": klasor.name, "kategori": bilgi.get("kategori") or TUR_KATEGORI[bilgi["tur"]],
            "tur": bilgi["tur"], "etiketler": etk, "aciklama": bilgi["aciklama"], "ayirt": bilgi["ayirt"],
            "gorsel": f"/assets/img/urun/{slug}.webp", "alt": bilgi.get("alt") or bilgi["aciklama"].rstrip("."),
            "one_cikan": bilgi.get("one_cikan", "").lower() in ("evet", "true", "1"), "eski": [],
            # ana gorsel sahibin kendi fotografi: sayfada "kendi uretimimizden" yazar
            "foto": "atolye"}
    return {"tur": "yeni", "urun": urun, "ana": fotolar[0], "serit": fotolar[1:], "bilgi": bilgi}


def uygula(plan: dict, urunler: list, secim: dict) -> str:
    u = plan["urun"]
    if plan["ana"]:
        im = ac(plan["ana"])
        webp(ImageOps.fit(im, (900, 1200), Image.LANCZOS), URUN_IMG / f"{u['slug']}.webp")
        webp(ImageOps.fit(im, (450, 600), Image.LANCZOS), URUN_IMG / f"{u['slug']}-sm.webp")
        urunler.append(u)
    liste = secim["urunler"].setdefault(u["slug"], [])
    n = len(liste)
    for foto in plan["serit"]:
        n += 1
        while f"{u['slug']}-{n}" in secim["fotograflar"]:
            n += 1
        anahtar = f"{u['slug']}-{n}"
        im = ac(foto)
        im.thumbnail((1200, 1200), Image.LANCZOS)
        webp(im, SERIT_IMG / f"{anahtar}.webp")
        kucuk = im.copy()
        kucuk.thumbnail((im.width // 2, im.height // 2), Image.LANCZOS)
        webp(kucuk, SERIT_IMG / f"{anahtar}-sm.webp")
        secim["fotograflar"][anahtar] = {
            "src": f"/assets/img/secimler/{anahtar}.webp",
            "alt": plan["bilgi"].get(foto.name) or f"{u['ad']}: atölyemizden yakın çekim {n}",
            "width": im.width, "height": im.height, "source": foto.name,
            "source_sha256": hashlib.sha256(foto.read_bytes()).hexdigest()}
        liste.append(anahtar)
    if not liste:
        del secim["urunler"][u["slug"]]
    ek = f"ana görsel + {len(plan['serit'])} şerit" if plan["ana"] else f"{len(plan['serit'])} şerit fotoğrafı"
    return f"{plan['tur']:6} /urun/{u['slug']}/  ({ek})"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    gelen = Path(sys.argv[1]) if len(sys.argv) > 1 else KOK / "yeni-fotograflar"
    klasorler = sorted(p for p in gelen.iterdir() if p.is_dir() and not p.name.startswith("_"))
    if not klasorler:
        print(f"{gelen} içinde işlenecek klasör yok.")
        return
    ham = URUNLER.read_text(encoding="utf-8")
    urunler = json.loads(ham)
    etiketler = {e["slug"] for e in json.loads(ETIKETLER.read_text(encoding="utf-8"))}
    secim = json.loads(SECIMLER.read_text(encoding="utf-8"))

    planlar, hatalar = [], []
    for k in klasorler:
        try:
            planlar.append((k, plan_cikar(k, urunler, etiketler, secim)))
        except ValueError as e:
            hatalar.append(f"{k.name}: {e}")
    yeni_sluglar = [p["urun"]["slug"] for _, p in planlar if p["tur"] == "yeni"]
    if len(yeni_sluglar) != len(set(yeni_sluglar)):
        hatalar.append("iki klasör aynı adrese düşüyor: " + ", ".join(yeni_sluglar))
    if hatalar:
        print("HİÇBİR ŞEY YAZILMADI. Düzeltilecekler:\n  " + "\n  ".join(hatalar))
        sys.exit(1)

    arsiv = gelen / "_islendi" / datetime.date.today().isoformat()
    for k, plan in planlar:
        print(uygula(plan, urunler, secim))
        arsiv.mkdir(parents=True, exist_ok=True)
        shutil.move(str(k), str(arsiv / k.name))
    URUNLER.write_text(json.dumps(urunler, ensure_ascii=False, indent=1) + ("\n" if ham.endswith("\n") else ""),
                       encoding="utf-8")
    SECIMLER.write_text(json.dumps(secim, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Şimdi: python scripts/sayfa-uret.py")


if __name__ == "__main__":
    main()
