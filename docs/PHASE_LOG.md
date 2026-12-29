# Faz günlüğü

## 13 Ekim 2026 — SEO/GEO, Instagram kanıtları ve iletişim bağlantıları

Yetki: kullanıcı mevcut araştırmaya göre iyileştirme istedi; hizmet girişlerinin
zaten yeterli olduğunu belirtti ve WhatsApp/Instagram bağlantılarını öncelikledi.

Karar: mevcut hizmet metinlerini korumak; gerçek export örneklerini kullanmak;
sayfa bağlamı taşıyan statik WhatsApp bağlantıları ve görünür Instagram erişimi
sağlamak. Özel müşteri yazışmaları yerine kamuya paylaşılmış üretim örnekleri
siteye işlendi. Araştırma ve teknik gerekçeler `SEO_GEO_2026-10-13.md` içindedir.

Etki: ortak şablon, 185 sayfa, 149 ürünün fiyat şeması; 3 story görseli ve 7 ürün notu.
Risk: sabit mobil iletişim alanının kaplama davranışı; tahmini teklif kaldırıldığı
için ürün zengin sonucu uygunluğunun azalması. Canlıya değişiklik gönderilmedi.
Geri dönüş: `3cee049` ve dosya listeleriyle yalnız bu turun yerel değişikliklerini
geri al; yeni dosyalarda proje sınırını doğrula. Arşiv/mesaj kaynakları değişmedi.
Doğrulama: üretim, iletişim regresyonu ve JS sözdizimi kontrolleri başarılı;
genel denetimde yüksek/orta hata yok, 80 eski düşük uyarı var. Bağlı tarayıcı
olmadığı için ekran ve uygulama geçişi doğrulaması tamamlanamadı.

Durum: yerel geliştirme aşaması tamamlandı. Kullanıcının faz sonunda durma
talimatı gereği yayın aşamasına geçilmedi. Sonraki adım: görsel önizleme ve
yayın onayı sonrasında mevcut Coolify akışıyla yayın; ardından canlı doğrulama.

## 13 Ekim 2026 — Onaylanan yayın aşaması

Yetki: kullanıcı önceki yayın sorusunu alıntılayarak "yayın aşamasına geç" dedi.
Karar: mevcut master → GitHub Actions → Coolify akışıyla onaylanan dosyaları yayınla.
Etki: 185 sayfanın iletişim/SEO çıktıları, 3 story görseli ve 7 üretim notu.
Risk: dağıtım sırasında kısa erişim kesintisi ve mobil iletişim alanının yerleşimi.
Bağlı tarayıcı bulunmadığından görsel ekran kontrolü hâlâ doğrulanamadı.
Geri dönüş: bu yayın commit'ini git revert ile geri alıp master'a gönder; mevcut
dağıtım akışı önceki site dosyalarını yeniden yayınlar. Başlangıç: 3cee049.
Doğrulama: yayın öncesi kapsam listeleri birebir eşleşti (195 izlenen, 10 yeni dosya).
186 HTML denetiminde yüksek/orta hata yok; 80 önceki düşük uyarı sürüyor.
185 sayfa, 1114 WhatsApp, 543 Instagram ve 149 ürün denetiminde sıfır hata;
JavaScript sözdizimi kontrolü başarılı. Uzak master başlangıç commit'iyle aynı.
Sonraki adım: commit/push, dağıtım takibi ve canlı dosya/bağlantı doğrulaması.

### Yayın sonucu

Yayın commit'i: `c442513adb63c80bfd646cd377499f332be79c7b`.
GitHub Actions: https://github.com/Sefa-Yuzuak/3dartolyemizweb/actions/runs/38393143822
İş akışı başarılı. İlk kontrol eski sürümü gösterdiği için iş akışı sonucu tek
başına yayın kanıtı sayılmadı; Coolify'ın dağıtımı tamamlaması beklendi.
Ardından sorgu eki olmadan canlı 185 sayfa ile CSS, JS, üç yeni WebP,
sitemap.xml, robots.txt ve llms.txt (toplam 193 URL) HTTP 200 verdi ve yerel
dosyalarla birebir eşleşti (metin dosyalarında yalnız CRLF/LF normalize edildi).
Böylece yerel denetimden geçen WhatsApp alıcı/sayfa bağlamı ve Instagram profil
hedeflerinin canlı HTML'ye ulaştığı doğrulandı. Dış uygulama açılışı test edilmedi.
docs/PHASE_LOG.md, content/urunler.json, scripts/iletisim.py, .local-research/
ve requirements-build.txt canlıda 404; araştırma/geliştirme dosyaları sunulmuyor.
Tarayıcı bağlı olmadığından mobil/masaüstü görsel kontrol sınırı devam ediyor.
Kesin geri dönüş: `git revert c442513adb63c80bfd646cd377499f332be79c7b` ardından
`git push origin master`; dağıtımdan sonra önceki dosyaların canlı eşleşmesini kontrol et.
Durum: onaylanan yayın aşaması tamamlandı. Yeni bir geliştirme fazı başlatılmadı.

## 14 Ekim 2026 — WhatsApp bağlantı önizlemesinde yazılı logo

Yetki: kullanıcı maket bağlantısının WhatsApp önizlemesindeki atölye fotoğrafını
Artölyemiz yazılı logosuyla değiştirmeyi istedi. Mevcut logo.jpg işareti korunarak
1200×630 PNG paylaşım kartına 3D ARTÖLYEMİZ yazısı eklendi. Yeni dosya adı
artolyemiz-paylasim-logo-v1.png; eski görsel URL'si yeniden kullanılmadı.
Genel resmi kullanan 12 sayfanın OG/Twitter etiketleri ortak şablondan üretildi.
Ürüne özel görsel kullanan sayfalar genel logo boyut/açıklamasını devralmıyor.

Etki: 12 HTML, şablon üreticisi ve yeni marka kartı/üretim betiği. Risk: WhatsApp
önbelleği eski önizlemeyi tutabilir; dağıtımda geçici erişim kesintisi olabilir.
Geri dönüş: bu değişikliği taşıyan yayın commit'ini git revert ile geri alıp
git push origin master; yayın öncesi HEAD 01b85ab864b0cba2dd829967fd29ef5b4ebbbfd6.
Doğrulama: görsel 1200×630, 86.062 bayt; yazı ve logo görsel olarak incelendi.
186 sayfa denetiminde yüksek/orta hata yok, önceki 80 düşük uyarı değişmedi.
185 sayfa/1114 WhatsApp/543 Instagram/149 ürün iletişim denetiminde sıfır hata.
Sonraki adım: mevcut GitHub/Coolify akışıyla yayın ve canlı içerik eşleşmesi.
WhatsApp uygulamasındaki önbelleğin yenilendiği ayrıca doğrulanmış değildir.

Yayın sonucu: 480b4f010e889ea8b3beb17be9342bc2d3ba3412 yayımlandı.
GitHub Actions 38540407191 başarılı. WhatsApp User-Agent başlığıyla sorgu eki
olmadan canlı 12 HTML ve yeni PNG kontrol edildi: 13/13 HTTP 200 ve yerel
içerikle birebir eşleşme (HTML'de CRLF/LF normalize edilerek). PNG image/png
olarak sunuluyor. Kesin geri dönüş: git revert 480b4f0 ve git push origin master.
Site tarafındaki önizleme değişikliği tamamlandı; uygulama içi önbellek veya
önceden gönderilmiş mesajın kartının yenilendiği iddia edilmiyor.


## 2026-10-14 — Fotoğraf arşivi seçimi ve tam kadraj yerleşimi

- Yetki: sahibi tüm site görsellerinin incelenmesini ve uygun fotoğrafların kullanılmasını istedi; önceki yayın yetkisi sürüyor.
- Etki: ana açılış, 8 hizmet sayfası, 6 ürünün ek fotoğrafları, Garfield ana fotoğrafı, ürün/galeri CSS. 17 seçilen fotoğraf, 34 WebP dosyası, toplam 2.131.518 bayt.
- Gerekçe ve kaynaklar: `docs/GORSEL_INCELEME_2026-10-14.md`, `content/gorsel-secimleri.json`. Tüm 1.980 farklı arşiv fotoğrafı önizlemeyle tarandı; seçilen adaylar büyük boyutta kontrol edildi.
- Risk: ek görsel yükü ve tam kadrajda kenar boşlukları. Küçük WebP/srcset/lazy loading kullanıldı; kaynak fotoğraflar ve eski varlıklar korundu.
- Geri dönüş: bu yayın commit'ini `git revert <commit>` ile geri al ve master'a gönder. Önceki HEAD c6ed4ad.
- Doğrulama: üretim başarılı; 186 HTML yüksek/orta 0, önceki düşük 80. 1.114 WhatsApp ve 543 Instagram bağlantısı, hata 0. Chromium 390/1440 genişliklerinde 16 rota × 2 = 32 kontrol; taşma, bozuk resim, JS hatası 0. Ana galeri lightbox iki boyutta açıldı ve görsel olarak incelendi.
- Sonraki adım: yayın iş akışı ve canlı HTML/medya eşleşmesini doğrula.

### Canlı sonuç

- Görsel yayın: `e73163b1453015d315fd2496d5f3251a4fc7e58b`.
- Son başlık düzeltmesi: `60ceef2e8265d5970906a02d2fc3935733947d41`; farklı köpek siparişleri aynı tek çalışma gibi sunulmuyor, ArtoPop fotoğrafı kutu içeriğinden örnek olarak adlandırılıyor.
- GitHub yayın iş akışları 38543932763 ve 38544143409 başarılı.
- WhatsApp User-Agent ile 16 sayfa, 34 yeni WebP, CSS, galeri JS ve logo PNG: toplam 53/53 HTTP 200 ve yerel sürümle içerik eşleşmesi. HTML satır sonları karşılaştırma öncesi normalize edildi; görseller birebir byte/SHA eşleşti.
- Genel WhatsApp kartında `artolyemiz-paylasim-logo-v1.png` korunuyor. WhatsApp uygulamasının eski mesaj önbelleği ayrıca doğrulanmadı.
- İş tamamlandı. Tam görsel değişikliğini geri almak gerekirse önce `60ceef2`, sonra `e73163b` revert edilir ve sonuç master'a gönderilir. Kaynak fotoğraflara dokunulmadı.

## 2026-10-14 — Ana sayfa doğum günü bölümünün görsel düzeltmesi

- Kullanıcı bulanık ve kırpılmış figür fotoğrafının kötü göründüğünü bildirdi. Ana sayfadaki görsel, kendi Instagram arşivindeki gerçek figür boyama etkinliğiyle değiştirildi.
- Kaynak: `media/posts/202505/18085007572725146.jpg`, SHA256 `fa656bb6ff481ccbabaf788a65a258d236a1f7fcf04c9ff93a3fa5ec6ec75e97`. Paylaşım açıklaması 10 Mayıs 2025 Asil Cafe etkinliğini doğruluyor. Fotoğraf belirli bir doğum günü etkinliği olarak etiketlenmedi.
- 1080 ve 540 piksel WebP, responsive srcset, etkinlik odaklı kadraj, beyaz çerçeve ve açıklama eklendi. Detay bağlantısının rengi düzeltildi.
- Etki: ana sayfanın etkinlik bölümü ve yalnız bu bölüme ait CSS. Risk: mobil kadraj/hizalama. Eski görsel korundu.
- Doğrulama: Chromium 390/1440 piksel ekranlarda yatay taşma, bozuk görsel ve JavaScript hatası yok. İki görünüm görsel olarak incelendi; WhatsApp paylaşım logosu korundu. `git diff --check` temiz.
- Yayın: mevcut kullanıcı yayın yetkisiyle master/Coolify akışı. Geri dönüş: bu değişikliğin commit'ini `git revert` ile geri alıp master'a push et; ana sayfa ve CSS içerik eşleşmesini doğrula.

## 2026-10-15 — Canlı site, erişilebilirlik ve rakip denetimi

- İstek: siteyi global standartlar ve benzer rakiplerle baştan sona kontrol et.
- Sonuç: `docs/SITE_DENETIMI_2026-10-15.txt`; 12 öncelikli bulgu, 6 rakip/süreç örneği, kaynaklar ve ölçüm sınırları.
- 185 canlı URL HTTP 200; yerel 186 HTML denetimi yüksek/orta 0, düşük 80. İletişim kontrolü hata 0.
- 10 rota × 3 genişlik = 30 Chromium kontrolü; taşma/bozuk görsel/JS hatası yok. Kontrast, klavye odağı ve lightbox odak kaçışı doğrulandı. Mobil ana sayfa uzunluğu ve üretim notuna bağlı yanlış görsel etiketi önceliklendirildi.
- Üç kontrollü laboratuvar hız testi; medyan LCP 1,364 sn. PSI API 429; saha verisi ve INP yok, CWV uygunluğu iddia edilmedi.
- Etki yalnız yerel denetim/rapor dosyaları; canlı değişiklik ve yayın yok. Geri dönüş bu turda eklenen rapor/denetim dosyalarını ve bu kaydı kaldırmaktır.
- Sonraki adım: rapordaki doğruluk/erişilebilirlik düzeltmeleri, ardından mobil düzen ve teklif akışı. Bu faz denetimle tamamlandı; düzeltmeler uygulanmış sayılmıyor.

## 2026-12-16 — Güncel araştırmaya göre SEO/GEO

- Başlangıç: yerel klasör 7 commit gerideydi; `git pull --ff-only` ile `e1c2fba`'ya getirildi.
- Etki: site haritasında 193 adrese doğru lastmod (yeni `scripts/sayfa_tarihleri.py`, `content/sayfa-tarihleri.json`); ana sayfada WebSite şeması, LocalBusiness alternateName/logo; kayıtla kanıtlanan 2 ürünün fotoğraf etiketi. 10 HTML + sitemap değişti.
- Gerekçe, kaynaklar ve sahibin yapacakları: `docs/SEO_GEO_2026-12-16.md`.
- Doğrulama: iki üretim (ikincisinde değişiklik 0); denetim yüksek/orta 0, düşük 60; iletişim hata 0; JSON-LD hata 0.
- Yayın yapılmadı. Geri dönüş: bu turun commit'ini `git revert`.

## 2026-12-16 — Derin araştırma; Sevgililer Günü sayfası ve 3D harita genişletmesi

- Araştırma: `reports/Artolyemiz SEO GEO derin araştırma.md` (notlar `research_notes/`; ikisi de git'e eklenmedi).
- Yeni sayfa `/sevgililer-gunu-hediyesi/` (`scripts/sayfa-uret.py`, SAYFALAR): çift figürü, anlamlı yerin haritası, evcil hayvan, hazır tasarımlar; 8 ürün kartı; son sipariş tarihi `sevgililer_takvimi()` ile SURE'den hesaplanır (yoğun dönem 14 gün + kargo 3 gün), 14 Şubat geçince yıl kendiliğinden atlar. Görseller: kayıtlı atölye fotoğrafları `kalpli-cift-figuru`, `kopek-figur-cift`.
- `/3d-harita-rota-maketi/`: Kavaklıdere 5K örnek çalışması, "Hangi koşular için?", logo satırı, iki yeni SSS (GPX nereden alınır, maraton bitirene hediye), Sevgililer Günü bağlantısı, bitmiş harita fotoğrafı (`kosu-rotasi-3d-sehir-haritasi-1`). Başlık ve açıklama değiştirilmedi.
- Blog `3d-baski-hediye-fikirleri`: fiyatlar kaldırıldığı hâlde "fiyatlar ürün sayfalarındaki aralıklardan" diyen cümle düzeltildi; yeni sayfaya bağlantı.
- Doğrulama: iki üretim (ikincisinde değişiklik 0); 195 sayfa denetimi yüksek/orta 0, düşük 60; iletişim hata 0; yeni ve harita sayfasında JSON-LD geçerli; yerel sunucuda iki sayfa açıldı, bozuk görsel 0.
- Sahibin teyidi gereken: önerilen son sipariş tarihleri (kargo 28 Ocak, elden 31 Ocak 2027).
- Yayın yapılmadı. Geri dönüş: bu turun commit'ini `git revert`.

## 2026-12-28 — Sade tasarım ve kısa ana sayfa

- İstek: siteyi derin araştırmayla yenile; sakin, göz yormayan, karmaşık olmayan düzen.
- Ana sayfa: fotoğraflı giriş, altı iş türü, sipariş adımları, sekiz seçilmiş iş, yorumlar, etkinlik, SSS, konum, üç yazı. Telefonda (375 px) yükseklik 35.302 → yaklaşık 10.300 px. Kayan şeritler, 34 karelik galeri ve üretim videoları ana sayfadan çıktı; işler `/urun/`, üretim `/atolyemiz/` sayfasında.
- Sayı bandı kaldırıldı: HTML notuna göre sayılar ölçülenin iki katıydı (ölçülen: 397 sipariş, 172 figür, yaklaşık 4.518 parça).
- `ANA_VITRIN`: yalnız fotoğrafı kendi üretimimiz diye kayıtlı sekiz ürün. Bölüm başındaki yorum sayısı 3; kalanı "diğer yorumlar" altında.
- Yeni: `/urun/` araması (`urun/arama.json`), ürün sayfasında WhatsApp taslağına boy/adet/boya/tarih ekleyen form (siteye veri gitmez), CSS/JS için içerikten sürüm damgası.
- Renk: düğme ve bağlantı koyulaştırıldı (AA); gölge, eğik kart ve kaydırma animasyonu kaldırıldı.
- `assets/js/gallery.js` ve `scripts/galeri-html.py` artık sayfalarda kullanılmıyor; silinmedi.
- Fiyat eklenmedi; iletişim çubuğu, paylaşım görseli ve geliştirici notu korundu. Geniş ekranda çubuk gizlenir, üstteki WhatsApp düğmesi kalır.
- Geri dönüş: bu turun commit'ini `git revert`.

## 2026-12-28 — Araştırma sonrası düzeltmeler: bilgi kutusu, ödeme sözü, ürün metni

- Kaynak: `reports/Artolyemiz tasarım UX SEO GEO araştırması 2026-12-28.md`.
- Hizmet sayfalarının ilk ekranında bilgi kutusu (`KUNYE`): boy, süre, boya, gereken. Değerlerin hepsi sayfada zaten yazılı olgular. Tamir ve modellemede kutu yok; harita boyu bilinmediği için yazılmadı.
- "Modelin videosunu görüp onaylamadan ödeme almıyoruz" sözü ana sayfa, figür, maket, harita ve Sevgililer Günü sayfalarında öne alındı (`SSS_ODEME` ile aynı kural).
- Figür sayfasına teslim süresi sorusu eklendi; doğum günü sayfası etkinlik fotoğrafıyla açılıyor.
- Ürün sayfaları: 150 sayfada tekrar eden dört paragraf ve üç soru yerine bilgi kutusu, hizmet sayfasına bağlantı ve dört benzer iş. Sayfa başına ortak metin ortalama 155 → 25 kelime.
- Geri dönüş: bu turun commit'ini `git revert`.
