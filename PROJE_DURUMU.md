# ERP proje hafızası ve devam notu

Son güncelleme: 12 Aralık 2026 (Europe/Istanbul).

## 12 Aralık: GitHub bağlantısı

Kullanıcının talebiyle yerel Git deposu `main` dalında oluşturuldu ve
GitHub'da `https://github.com/halilacikgozz/erp` özel deposu oluşturuldu.
`.gitignore` sanal ortam, SQLite, media, geçici dosyalar, ortam dosyaları ve
veritabanı/arşiv yedeklerini dışarıda tutar; gönderilecek dosya listesi kontrol
edildi. `.dockerignore` içine `.git/` eklendi. Uygulama kodu değiştirilmedi,
test veya Docker/HTTP kontrolü yapılmadı; kaynak PDF'ler yeniden okunmadı.
İlk commit `131319f` oluşturuldu ve `main` GitHub'a başarıyla gönderildi;
yerel dal `origin/main` izliyor. Sonraki kullanım: diğer bilgisayarda özel depoyu klonla,
`docker compose up --build -d` çalıştır; güncellemelerde `git pull --ff-only`
ve ardından aynı Compose komutunu kullan. Veritabanı ve media Git ile
eşitlenmez. Diğer bilgisayardaki kurulum bu oturumda yapılmadı.

## 12 Aralık: başka bilgisayara Docker ile taşıma rehberi

Kullanıcı Docker kurulu başka bilgisayara taşıma adımlarını sordu. Compose,
Dockerfile, .dockerignore, Django ayarları ve seed_demo kodu okundu. Kod
değiştirilmedi. PostgreSQL verisi `erp_db`, yüklenen dosyalar `erp_media`
Docker volume'lerinde; proje klasörünü kopyalamak bunları taşımaz. SQLite
dosyası Docker PostgreSQL verisinin yedeği değildir. Mevcut port yalnızca
127.0.0.1:8000 üzerinde; hedef bilgisayarda localhost ile açılır.

Rehber: eski bilgisayarda yazmayı durdurup PostgreSQL SQL dökümü ve media
arşivi al; proje ve iki yedeği hedefe kopyala; Compose ile başlat, web'i
durdurarak SQL'i hedef DB'ye yükle, web'i başlatıp media arşivini aç ve
servis/HTTP/verileri doğrula. Bu oturumda yedekleme, taşıma, Docker/HTTP
kontrolü veya test çalıştırılmadı; kaynak iş akışı PDF'leri bu altyapı
sorusunda yeniden okunmadı. Kullanıcının veri taşıma mı temiz kurulum mu
istediği henüz kesin değil; rehber veri koruyan yolu ve temiz kurulum
seçeneğini ayırıyor. Sonraki adım: hedef işletim sistemine göre adımları
uygulamak ve kayıtlar/ekler doğrulanana kadar eski bilgisayarı korumak.

## İlk okunacak özet

Kullanıcı her oturumda önce bu notun okunmasını ve çalışma sonunda güncellenmesini
istedi. Bu kural kökteki `AGENTS.md` içinde de kayıtlı.

Mevcut aşama: Eski Django üretim/sevk demosuna ek olarak satıştan üretim
planlamaya aktarım, çok malzemeli reçete, siparişe özel detay ve dosyalar,
ondalıklı stok/lot ayırma, satın alma talepleri, kalıp talepleri ve iç/dış
operasyon terminleri için ilk uygulama dilimi eklendi. Tam ERP/MRP tamamlanmadı.
9 Aralık değişiklikleri Docker ile yeniden build edilerek çalıştırıldı; yeni
migration PostgreSQL üzerinde uygulandı. 17 test Docker/PostgreSQL üzerinde
geçti; ana sayfa ve yeni modüllerin HTTP 200 yanıtları doğrulandı. 10 Aralıkta
sipariş teknik alanları eklendi, 0003 migration uygulandı ve toplam 23 test
SQLite ile PostgreSQL üzerinde geçti; ayrıntıları aşağıda.

## 11 Aralık: kalan işlerin kod üzerinden değerlendirilmesi

Kullanıcı kalan işleri sordu; durum notu ve mevcut modeller, formlar, URL'ler,
planlama servisleri, ilgili view işlemleri ve test adları karşılaştırıldı.
Uygulama kodu değiştirilmedi, yeni test veya canlı Docker/HTTP kontrolü yapılmadı.
Kaynak PDF'ler yeniden incelenmedi. Son 23 test sonucu 10 Aralık doğrulamasıdır.

İlk kullanıcı senaryosunun giriş/talep tarafı mevcut; uçtan uca kapanışı eksik:
satın alma requested→ordered ile sınırlı, mal kabul ve stok artışı geçişi yok;
yeni planlama akışının üretim/kalite/sevk bağlantısı engelli. Dış hizmetler
listeleniyor ama hizmet satın alma ve teslim/kabul modeli yok. Kalıp seçimi
ve basit üretim tamamlama var, kapasite/makine çakışması yok. Reçete düzenleme,
revizyon, stok ayırmayı geri alma, plan/sipariş revizyon-iptal, çok kalemli ana
sipariş ve müşteri/tedarikçi/personel kartları eksik. Kullanıcı/rol/firma
üyeliği ve tarayıcıda uçtan uca kabul kontrolü eksik olmaya devam ediyor.

**Teknik öneri, kullanıcı tarafından yeni geliştirme yetkisi değil:** önce
eski/yeni stok temelini birleştirip satın alma mal kabulünü (kısmi teslim,
kalite bekleyen/kabul/ret, lot girişi, sipariş ihtiyacına ayırma) tamamlamak;
sonra malzeme/kalıp/operasyon hazırlık durumundan iş emri ve üretim takibine
bağlamak. Yeni geliştirme istenirse ilgili kaynak akışlar yeniden incelenmeli
ve mal kabul/kalite ayrımı gibi açık iş kuralları kesinleşmiş varsayılmamalı.

## 10 Aralık: diğer yazılımdan sipariş teknik parametreleri

**Kullanıcı talimatı:** Tek serbest metin alanı yerine diğer yazılımındaki
sipariş parametrelerini bulup sipariş girişinde ayrı alanlar olarak eklemek.

**İncelenen kaynaklar:** Kullanıcının diğer yazılımının yerel kopyası:
`/Users/halilacikgoz/Desktop/özdekan proje eski dosyalar/recentlyworkingproject23-11-26/OZDEKAN/`
altındaki `models.py` Order modeli, `static/siparis.html` sipariş formu ve
`main.py` create_order/create_orders_bulk işlemleri. Ayrıca Masaüstündeki
`proje12.zip` içindeki sipariş ekranı ve model kontrol edildi; teknik alanlar
aynı. Diğer yazılıma, arşivlere veya onların veritabanlarına değişiklik yapılmadı.
PDF'ler bu dar alan eşleştirme çalışmasında yeniden okunmadı; doğrudan diğer
uygulama kodu esas alındı.

**Eklenen alanlar ve eşleştirme:**
- productsize → `Order.product_size`: boyut / ebat (kaynakta serbest metin;
  yeni uygulamada da metin, sayısal en/boy/yükseklik varsayılmadı).
- producttype → `product_type`: ürün tipi.
- moldnumber → `mold_numbers`: bir veya birden fazla kalıp referans numarası.
- volume_per_piece → `volume_per_piece`: Decimal, üç ondalıklı, pozitif
  dm³/adet; toplam sipariş hacmi adet ile çarpılarak ayrıca gösterilir.
- serial_start → `serial_start`: en az 1, varsayılan 1.
- lot_number → `lot_number`: sipariş lot referansı.
- person_id/person adı → `responsible_person`: bu projede personel kartları
  olmadığı için şimdilik isim metni. Diğer yazılımdaki ID'ler taşınmadı.
- Kaynaktaki name/ordernumber/quantity mevcut müşteri+ürün, sipariş numarası
  ve adet alanlarıyla karşılanır. Kaynak sipariş UI'sı hacim birimini sabit
  dm³ gönderiyor; bu uygulamada da hacim etiketi açıkça dm³/adet. Sipariş adedi
  veya stok birimi hacim olarak değiştirilmedi.

**Uygulama:** Yeni sipariş artık dar yan panel formu yerine ayrı sayfada
(GET/POST `/firma/<cid>/yeni/`) sipariş ve teknik bilgi gruplarıyla girilir.
Django ModelForm firma kapsamındaki ürünleri doğrular; hatada girilen değerleri
korur. Sipariş detayında teknik alanlar düzenlenebilir, ek müşteri talepleri
serbest metni ve dosya yükleme korunur. Planlamaya aktarılınca aynı teknik
parametreler salt okunur görünür ve önceki düzenleme kilidi geçerlidir.
Kalıp referans metni otomatik fiziksel kalıp ataması/üretim talebi oluşturmaz;
bu işlem planlama ekranında ayrı yapılır. Teknik alanlar uygulanmayan ürünler
ve mevcut kayıtlarla uyumluluk için boş bırakılabilir. Eski serbest metin
notlarından tahmini parametre çıkarımı yapılmadı. Migration `core.0003` yeni
alanları ekler; eski detay metnini korur.

**Doğrulama ve çalıştırma:** SQLite test DB üzerinde 23 test geçti; migration
uyumsuzluğu yok. `docker compose up --build -d` başarılı; PostgreSQL healthy,
web Up. PostgreSQL'de 0001/0002/0003 uygulanmış. Docker/PostgreSQL geçici test
DB'sinde de **23 test geçti**. Altı yeni test: tüm alanların doğru kaydı ve
hacim hesabı; hatalı sayısal değerlerin reddi ve form korunması; boş teknik
bilgilerle geriye uyumluluk; tekrar sipariş no/yabancı firma ürününün reddi;
düzenleme/planlamaya aktarım/kilit ve parametrelerin gösterimi; hatalı düzenlemede
eski değerlerin korunması. Gerçek sunucuda yeni sipariş HTTP 200 verdi ve yedi
yeni form alanının tamamı HTML'de doğrulandı. Tarayıcıda görsel/manuel etkileşim
testi yapılmadı; kalıcı DB'ye kontrol siparişi eklenmedi. Mevcut Docker volume'leri
korundu.

**Sonraki somut adım:** `/firma/1/yeni/` üzerinden teknik parametreleriyle
sipariş girişini kullanıcıyla doğrulamak; ardından dosya/planlama senaryosunun
uçtan uca tarayıcı kontrolü. Personel kartı bağlantısı ve çok kalemli ana
sipariş yapısı bu çalışmaya dahil edilmedi; kaynak yazılımda bulunmaları bu
projede uygulanmış oldukları anlamına gelmez.

## 9 Aralık: çalıştırma sonrası kontrol

Kullanıcı Docker'ı çalıştırıp kontrol istedi. İlk kontrolde db healthy ve web
Up olmasına rağmen web konteynerinin 5 Aralık kodunu çalıştırdığı, yalnızca
0001 migration'ının bulunduğu görüldü. `docker compose up --build -d` ile
güncel kod build edildi ve web yeniden oluşturuldu. Mevcut PostgreSQL volume'ü
korundu; dosyalar için erp_media volume'ü oluşturuldu.

- db healthy, web Up; adres `http://127.0.0.1:8000/`.
- PostgreSQL'de core.0001 ve core.0002 uygulanmış.
- `docker compose exec -T web python manage.py test`: **17 test geçti**,
  geçici PostgreSQL test DB'si kullanıldı ve sonunda kaldırıldı.
- Ana sayfa yönlendirmesi sonrası HTTP 200; yeni navigasyon başlıkları mevcut.
- Ürün/reçete, planlama, satın alma, kalıphane ve stok sayfaları çalışan HTTP
  sunucusunda ayrı ayrı 200 verdi.
- Tarayıcı görsel/etkileşim kontrolü ve gerçek eşzamanlı istek testi yapılmadı;
  kalıcı veriye kontrol siparişi veya malzeme eklenmedi. PDF'ler tekrar okunmadı.

**Sonraki somut adım:** çalışan yeni ekranlarda kullanıcı senaryosunu tarayıcıda
uçtan uca doğrulamak. Aşağıdaki ilk geliştirme kaydında belirtilen Docker'ın
kapalı olması ve migration'ın uygulanmamış olması bilgileri bu kontrol
öncesine aittir; güncel çalıştırma engeli yoktur.

## 9 Aralık 2026: kullanıcının belirlediği öncelik ve yapılan çalışma

**Kullanıcının istediği kapsam:** Öncelik satış/pazarlama, satın alma, ürün ve
reçete alanlarıdır. Sipariş oluşturulup ürün detayları/dosyalarıyla üretim
planlamaya gönderilecek. Planlamada hammadde/yarı mamul stoktan seçilip siparişe
ayrılacak; eksikler satın almaya gönderilecek. Mevcut kalıp seçilecek, olmayan
kalıp kalıphaneye üretim talebi olacak. İç operasyonlar (yapıştırma, kesme,
delme vb.) ve dış hizmetlerin deadline/terminleri girilecek. Bu, önceki teknik
öncelik önerisinin yerini alan açık kullanıcı talimatıdır.

**Kodda yapılanlar:**
- Satışta siparişe özel teknik detay ve çoklu dosya ekleme/indirme; kaydetme
  sonrasında üretim planlamaya gönderme. Dosya başına 20 MB ve uzantı kontrolü;
  indirme attachment yanıtıyla ve firma/sipariş filtresiyle yapılır.
- Ürün ve reçete ekranı: ürün, hammadde/yarı mamul kartı, birim, ondalık stok
  lotu, bir ürün başına reçete satırları ve mevcut kalıp oluşturma/listeleri.
- Planlamaya aktarımda reçete miktarı sipariş adediyle çarpılarak sipariş
  ihtiyaçlarına kopyalanır. Tekrar gönderim ihtiyaçları çoğaltmaz. Reçete
  değişiklikleri gönderilmiş siparişin malzeme ihtiyaçlarını değiştirmez.
- Planlama kuyruğu ve sipariş planı: lot seçerek kısmi/tam stok rezervasyonu,
  kalan ihtiyaç için tarihli satın alma talebi, siparişe ek malzeme ihtiyacı.
  Stok ve sipariş transaction/select_for_update ile kilitlenir; stok ve ihtiyaç
  üstü ayırma engellenir. Açık satın alma talebinden sonra aynı ihtiyaca yeniden
  rezervasyon engellenerek çifte tedarik azaltılır.
- Satın almada malzeme talepleri, miktar/termin/sipariş bağlantısı, tedarikçi
  girerek sipariş verildi durumu; dış operasyonlar hizmet ihtiyaç listesinde.
- Kalıp seçimi veya kalıphaneye tarihli üretim talebi; kalıphanede üretilen yeni
  kalıba kod verilerek tamamlama, sipariş planında hazır durumunun görülmesi.
- İç/dış operasyon adı, sorumlu birim/hizmet sağlayıcı, son tarih, not ve
  tamamlanma kaydı. Malzeme, kalıp ve operasyon terminleri sipariş teslim
  tarihinden sonra olamaz.
- Yeni modeller `core/models.py`, formlar `core/forms.py`, planlama servisleri
  `core/planning.py`, ekran/POST işlemleri `core/planning_views.py` içinde.
  Şema migration'ı: `0002_order_details_order_sent_at_order_stage_and_more`.
- Compose'a dosyalar için kalıcı `erp_media` volume'ü eklendi. `media/` ve
  `tmp/` Docker build kapsamından çıkarıldı. PostgreSQL volume'ü değiştirilmedi.

**Doğrulama:** `.venv/bin/python manage.py test` → **17 test geçti** (2 eski,
15 yeni). Yeni testler: 8 ürün/64 metal ve ayrı kg ihtiyacı; reçete kopyasının
korunması ve tekrar aktarım; kısmi rezervasyon/eksik satın alma; stok üstü,
negatif ve geçersiz ondalık miktarların reddi; iki siparişin aynı stoğu tekrar
ayıramaması (sıralı test); talep sonrası tekrar rezervasyonun reddi; tam stokta
satın alma gerekmemesi; termin sınırı; mevcut/yeni kalıp; iç/dış operasyon;
dosya yükleme/indirme ve aktarım sonrası detay kilidi; uygunsuz dosyanın atomik
reddi; firma filtresi; reçetesiz aktarımın reddi; yeni ekranların HTTP 200 ile
render edilmesi; yeni ürünle sipariş; tedarikçi/durum güncellemesi.
`manage.py check` temiz; `makemigrations --check --dry-run` yeni değişiklik yok.
Testler geçici SQLite DB kullandı. PostgreSQL eşzamanlı kilit davranışı, gerçek
HTTP sunucusu ve tarayıcı görsel/etkileşim testleri **yapılmadı**.
`docker compose ps` Docker socket bulunamadı hatası verdi: Docker daemon
çalışmıyor. Docker başlatılmadı; yerel runserver'a geçilmedi. Yeni migration
kalıcı demo SQLite veya PostgreSQL veritabanına uygulanmadı.

**Bu oturumda kaynak incelemesi:** Satış/pazarlama, satın alma ve üretim akış
PDF'lerinin tamamı metin ve görsel olarak; 28 sayfalık istek belgesinin s.2, 7,
8 ve 28'i görsel olarak incelendi. Poppler bulunmadığından macOS PDFKit ile
render edildi. Diğer kaynaklar yeniden okunmadı. Kaynaklardaki tam finans
onayı/girdi kalite/üretim gerçekleşmesi bu ilk dilimde uygulanmış sayılmaz.

**Kalanlar ve sınırlar:**
- Yeni planlama stoğu (`Material/MaterialLot`) eski tek malzemeli demo stoğundan
  (`Lot`) ayrıdır. Otomatik veri taşıma yapılmadı; iki liste stok ekranında
  açıkça ayrılır. Aynı gerçek stok iki sisteme birden girilmemeli. Eski demoyu
  korumak uygulama tercihidir; kalıcı stok mimarisi için veri geçişi gerekir.
- Yeni ürünler eski `Product.stock` alanı olmadan oluşturulur. Yeni planlamaya
  gönderilen siparişlerde eski start/produce/approve/ship endpoint'i engellenir;
  yeni reçete/rezervasyonlar henüz gerçek üretim ve sevke bağlanmadı.
- Reçete satırları eklenebilir; düzenleme/silme, sürüm yönetimi, çok seviyeli
  reçete patlatma, birim dönüşümü ve fire katsayısı yok. Sipariş tek ürünlüdür.
- Satın alma ilk dilimi talep ve sipariş verildi takibidir: teklif, fiyat,
  finans onayı, kısmi teslim, kalite kontrollü mal kabul, iptal/iade yok.
  Modeldeki received durumu için bu aşamada UI/geçiş yazılmadı.
- Dış hizmetler satın almada görünür; ayrı hizmet satın alma siparişi/fatura
  modeli yok. Kalıp seçimi kapasite/takvim rezervasyonu yapmaz.
- Detaylar ve ekler aktarım veya eski üretim başlangıcından sonra kilitlidir;
  revizyon/geri çekme akışı yok. Dosya depolaması DB transaction'ıyla tam
  atomik değildir; depolama hataları için temizleme/iyileştirme sonraki iştir.
- Kullanıcı girişi, rol ve firma üyeliği hâlâ yok. Firma ID filtresi gerçek
  yetkilendirme değildir; üretim ortamına hazır değildir.

**İlk geliştirme sonundaki devam adımı (çalıştırma kısmı yukarıda tamamlandı):** Docker kullanılabilir olduğunda
`docker compose up --build -d` ile migration'ı uygula, servisleri ve HTTP'yi
kontrol et; ardından ürün/iki reçete satırı/lot oluştur → sipariş ve dosya ekle
→ planlamaya gönder → kısmi stok ayır/eksiği satın almaya ilet → mevcut ve yeni
kalıp ekle → iç/dış operasyon terminlerini gir senaryosunu tarayıcıda doğrula.
**Teknik öneri (ayrı kullanıcı kararı değil):** sonrasında eski/yeni stok
verilerinin birleştirilmesi ve kalite kontrollü mal kabul; üretim/sevk bağlantısı,
revizyon ve yetkilendirme. Kullanıcı farklı öncelik verirse onu izle.

## Önceki oturumların kayıtları (2–5 Aralık; aşağıdaki eksikler tarihlidir)

5 Aralık oturumunda kullanıcı yalnızca kodun çalıştırılmasını istedi.
`AGENTS.md` ve bu dosya tamamen okundu; mevcut Django ayarları ve bağımlılık
dosyası kontrol edildi. Uygulama davranışı değiştirilmedi. Yerel sunucu
`.venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload` ile başlatıldı;
`http://127.0.0.1:8000/` HTTP 302 yanıtı verdi. Bu oturumda testler ve
tarayıcı etkileşim kontrolü yapılmadı; kaynak PDF'ler yeniden incelenmedi.
2 Aralık inceleme ve test sonuçları aşağıda tarihleriyle korunmuştur.

**Onaylanmış çalıştırma kararı (5 Aralık 2026):** Kullanıcı “bu programı
çalıştır/başlat” dediğinde Docker Compose kullanılacak:
`docker compose up --build -d`. Kullanıcı açıkça başka yöntem istemedikçe
yerel `.venv`/SQLite sunucusu başlatılmayacak. Docker engeli varsa bildirilecek;
yerel yönteme sessizce geçilmeyecek. Kural `AGENTS.md` içine de kaydedildi.
Son çalıştırma Docker ile tamamlandı: önceki yerel Django sunucusu 8000
portunu tuttuğundan durduruldu; `docker compose up --build -d` başarılı oldu.
`docker compose ps`: PostgreSQL servisi healthy, web servisi Up ve
`127.0.0.1:8000` portunda. Migration günlüğü uygulanacak yeni migration
olmadığını gösterdi. HTTP yönlendirmesi takip edilerek `/firma/1/` için
200 yanıtı doğrulandı. Mevcut PostgreSQL volume'ü korundu. Yeni test veya
tarayıcı etkileşim kontrolü yapılmadı. Sonraki başlatmada yine Docker kullan;
servis durumunu ve HTTP yanıtını doğrula.

**5 Aralık tarihli, 9 Aralık kapsamıyla güncelliğini yitiren öneri:** mevcut basit sipariş akışını gerçek, ayrı iş emri
ve vardiya/operasyon gerçekleşme kayıtlarına dönüştürmek; bunun için çok
malzemeli reçete, ölçü birimleri ve stok hareketi temelini önce kurmak.
Bu sıra teknik öneridir; önceki kullanıcı onayı olarak değerlendirilmemeli.
Kullanıcı 5 Aralık oturumunda uygulamayı çalıştırmayı istedi; geliştirmeye
başlama talimatı vermedi.

## Kaynak envanteri ve okumadan çıkanlar

Yollar bu dosyaya göredir. Üst klasörde 7 kaynak PDF ve `output/pdf` altında
önceden hazırlanmış 1 analiz PDF'si var. Akış şemaları metin ve görsel olarak,
28 sayfalık taranmış istek belgesi sayfa görselleri üzerinden incelendi.
16 Kasım haritası çok yoğun ve küçük yazılıdır; küçük ayrıntılarda uygulama
kararı vermeden daha yüksek çözünürlüklü inceleme yapılmalı. El yazılarının ve
yoğun tabloların bütün hücreleri birebir aktarılmadı.

| Kaynak | İçerik ve geliştirmeye etkisi |
| --- | --- |
| [Genel süreç](../özdekan%20süreç%20akışı.pdf) (1 s.) | Satış, sipariş kabulü, üretim planlama, stok, satın alma, laboratuvar, kalite, ürün gerçekleştirme ve sevk arasındaki ilişkiler. Demo bu zincirin yalnızca dar bir bölümünü kapsıyor. |
| [Satış ve pazarlama](../Satış%20Pazarlama%20Süreç%20Akışı.pdf) (1 s.) | Stok/kalıp ön kontrolü, teklif ve maliyet, sipariş kabulü, başlangıç/gecikme/sevk bildirimleri. Gecikme için en az 3 gün önce bildirim; sevkte ürün, adet, palet no, ölçü ve ağırlık isteniyor. |
| [Üretim](../ÜRETİM%20SÜREÇ%20AKIŞI_.pdf) (1 s.) | Kalıp ve makine uygunluğu, hamur/metal/sac birimleri, iş emirleri; giriş, ara ve son kontrol; uygunsuzluk, DÖF ve sevk kartı. |
| [Satın alma](../Satın%20alma%20Süreç%20Akışı.pdf) (1 s.) | Malzeme/hizmet talebi, onaylı tedarikçi, teklif, finans onayı, tedarikçi değerlendirme, girdi kontrol ve ret süreci. |
| [Laboratuvar](../LABORATUVAR%20SÜREÇ%20AKIŞI.pdf) (1 s.) | Tedarikçi numuneleri, vals/test baskısı, kopma-uzama/sertlik/yoğunluk testleri, hamur takibi, hamur LOT numarası, kabul/ret. |
| [16 Kasım MRP haritası](../Ozdekan16.11.2026.pdf) (1 s.) | Satış, üretim planlama/ürün gerçekleştirme, kalite/formlar, kalıphane, hamurhane ve metalhane dalları. Önceki analiz, haritadaki ayrıntıları ve açık kararları da ele alıyor. |
| [26 Kasım üretim programı istekleri](../üretim%20program%20istekleri%20261126.pdf) (28 s.) | Mevcut tablolar ve el yazısı yazılım talepleri; aşağıdaki sayfa dökümü geliştirme için ana somut referans. |
| [Önceki süreç analizi](../output/pdf/ERP_Surec_Analizi.pdf) (5 s., 25 Kasım 2026) | Karar boşlukları, form kodları, stok/kalite/rezervasyon ayrımı, reçete/rota, kapasite, izlenebilirlik ve genel ürün–firma kurulumu ayrımı. Kaynak işletme onayı değil, önceki analiz çıktısıdır. |

Not: Kaynak dosya adları macOS'ta ayrıştırılmış Unicode karakterleri içerebilir.
Bir bağlantı araçta çözümlenmezse üst klasörde dosyayı listeleyerek gerçek adını
bul; dosyanın silindiğini varsayma.

### 28 sayfalık istek belgesinin sayfa haritası

- s.1: Personel devam/çalışma bilgisi, giriş-çıkış ve personel takibi.
- s.2: Günlük/vardiyalık ana iş emri: pres, ölçüler, ürün tipi, kalıp, metal,
  sorumlu personel, hedef/gerçekleşen adet, süre, hamur ve sipariş bağlantısı.
- s.3–4: Boyanacak metal/yapıştırıcı işi: sipariş, ölçüler, kalite, planlanan,
  boyanan ve kalan adet; personel, m², kg ve çalışma dakikaları.
- s.5: Hamurhane iş emri: sipariş, ürün/katman/kesim bilgileri, karışım no,
  kg, personel; üretim dışı işler, dakika ve fire.
- s.6: Personelin esas işi dışındaki işler, başlama/bitiş/süre ve hata türleri.
- s.7–8: Ürün/kalıp teknik bilgi formları, boyut, yoğunluk ve ağırlık,
  hamur katmanları, sac ölçüleri/kat/adet, sipariş ve palet bilgisi.
- s.8: **5444 siparişi, 8 adet ürün, 8 metal katı ve toplam 64 metal** örneği.
  Demo `5444`, 8 adet ve `units_per_item=8` ile bu örneğe örtüşüyor.
  Belgedeki bütün teknik bilgiler demoya aktarılmış değildir.
- s.9: Gün içi baskı zamanları; pişme/doldurma/boşaltma ve mola etkisi.
- s.10–11: Personel günlük iş yükü ve hedef/gerçekleşen süreler; hamur,
  metal, üretim, kayıp ve arızalı miktarlarla ilişki.
- s.12: Ürünün eksik çıkma nedenleri ve nedenlere bağlı ürün/metal/hamur kaybı.
- s.13–15: Üretilen/sağlam gönderilen, hata türleri ve personel bazlı üretim,
  arızalı miktar ve malzeme tüketimi tabloları. s.15 küçük basılmış benzer özet.
- s.16–17: Günlük/vardiyalık ve toplam hedef, gerçekleşen, kayıp, arızalı ürün;
  metal ve hamur kullanım özetleri.
- s.18: Görsel incelemede boş sayfa.
- s.19: Aylık harici işler ve gündüz/gece çalışma dakikaları.
- s.20–21: Aylık eksik üretim ve hata nedenlerinin vardiya bazında özetleri.
- s.22–24: Ürün tipi/grubu bazında üretim ve hamur/metal kullanımı;
  eksik çıkma nedenlerinin aylık özeti.
- s.25–26: Aylık hamur ve metal takibi, gündüz/gece tüketimi, hazırlanan/boyanan,
  devir/fazla, kişi-dakika ve verimlilik alanları. Bazı kaynak hücrelerde
  `#SAYI/0!` var; bu hesaplar doğrulanmış iş kuralı gibi kopyalanmamalı.
- s.27: Makine iş zaman planı; sipariş–makine ataması, bitiş ve gecikme etkisi.
- s.28: Sipariş/iş listesi; müşteri, termin, üretim/sevk/kalan, metal ve hamur
  ihtiyaçları, hazırlık durumu ve yarı mamul yeterliliği.

## Belge–kod eşleştirmesi (2 Aralık incelemesi; yeni dilim yukarıda)

| İstenen yetenek | Kodda gerçekten bulunan | Kalan iş |
| --- | --- | --- |
| Sipariş ve teslim takibi (satış, istek s.28) | `Order`, yeni sipariş formu, müşteri/termin/adet, üretilen/onaylanan/sevk/kalan sayaçları | Teklif, revizyon, teknik resim, sipariş satırları ve müşteri kartları yok. |
| Firma bazlı ortak ERP (analiz s.5) | `Company`, firma filtresi, üretim açık/kapalı bayrağı; iki demo firma | Kimlik doğrulama, firma üyeliği, rol/yetki ve firma bazlı ayar/şablon yok. URL firma filtresi yetkilendirme değildir. |
| Lot ve stok ayırma (genel akış, analiz s.1/3) | `Lot.available`, ürünün tek lot bağlantısı, siparişte ayrılan miktar; başlangıçta tüm ihtiyaç ayrılır | Stok kartı ve lot ayrımı, depo, birim, giriş/çıkış defteri, kısmi rezervasyon, iptal/iade ve bloke kalite stoğu yok. |
| Ürün reçetesi/teknik bilgi (istek s.7–8) | `Product.units_per_item`, ürün adı, metin iş merkezi | Tek malzeme/tek oran; çok malzeme, kg/m²/adet/dm³, ondalık miktar, reçete sürümü ve rota yok. |
| İş emri ve planlama (üretim, istek s.2/27) | Siparişte `started`; iş emri listesi siparişleri gösteriyor | Ayrı iş emri modeli/numarası, operasyon, makine/kalıp kaydı, plan, kapasite ve çakışma kontrolü yok. |
| Vardiya gerçekleşmesi (istek s.2/5/10–17) | Üretim adedi, toplam tüketim ve malzeme firesi girilebiliyor | Vardiya/tarih/personel/süre ayrı alanlar değil; hamur ve metal ayrı tüketimler değil; iyi/hatalı/yeniden işleme ve nedenler yok. |
| Kalite (üretim/laboratuvar) | Üretilmiş miktar üzerinden kısmi onay; onaysız ürünün sevki engelleniyor | Numune, test sonucu/sınırı, giriş/ara/son kontrol ayrımı, ret, karantina, DÖF ve yetkili onay yok. |
| Sevk (satış/üretim, istek s.28) | Kısmi sevk, hazır/onaylı ve kalan miktar sınırı | Ayrı sevkiyat kaydı/satırı, palet, etiket, lot izlenebilirliği, evrak ve iade yok. |
| İşlem geçmişi | `Entry`: UUID token, etiket, miktar ve zaman; tekrar gönderim için token kontrolü | Kullanıcı/rol yok; tüketim/fire etikete metin olarak yazılıyor. Raporlanabilir hareket satırlarının yerini tutmaz. |
| Satın alma ve finans onayı | Uygulama yok | Talep–teklif–onay–sipariş–teslim–girdi kalite–stok zinciri. |
| Bildirimler ve raporlar | Sipariş metrikleri ve liste ekranları | Üç gün önce gecikme bildirimi, vardiya/ay raporları, neden ve verimlilik analizleri yok. |

## Önceki teknik durum ve doğrulama (2–5 Aralık)

- Teknoloji: Django 5.2 aralığı, Django templates, HTMX ve `core/static/erp.css`.
  `requirements.txt` ayrıca psycopg içeriyor.
- `core/models.py`: Company, Lot, Product, Order, Entry.
- `core/workflow.py`: start / produce / approve / ship geçiş kuralları.
- `core/views.py`: firma/sipariş ekranları, oluşturma ve işlem POST'ları,
  stok ve iş emri listeleri. İşlemler transaction ve select_for_update kullanıyor.
- `core/templates/`: workspace, navigation, module.
- Varsayılan DB `demo.sqlite3`; `PGHOST` varsa PostgreSQL. SQLite üzerinde
  select_for_update satır kilidi sağlamaz; eşzamanlı stok güvenliği PostgreSQL
  üzerinde ayrıca sınanmalı.
- `compose.yaml`: PostgreSQL 17 + web, migrate/seed_demo/runserver, port 8000.
  5 Aralık 2026: Docker ile başlatıldı; db healthy, web Up, HTTP 200 doğrulandı.
- Demo: Özdekan, 5444, 8 adet elastomer mesnet, tek ürün başına 8 sac,
  Pres 7; Örnek Ticaret, T-100, 8 bağlantı seti.
- Veritabanı salt okunur incelendi: iki sipariş de henüz başlatılmamış,
  tüm üretim/onay/sevk sayaçları 0; `core_entry` boş. Kodun akışı desteklemesi,
  kalıcı demo DB'de işlemlerin yapılmış olduğu anlamına gelmiyor.
- 2 Aralık 2026: `.venv/bin/python manage.py test` → **2 test geçti**.
  Üretim testi rezervasyon, kısmi üretim/onay, fazla sevkin reddi ve kısmi
  sevki; ticaret testi stok ayırıp sevki kapsıyor.
- `.venv/bin/python manage.py check` → sorun yok.
- `.venv/bin/python manage.py showmigrations` → `core.0001_initial` uygulanmış.
- Tarayıcı görsel/etkileşim doğrulaması bu oturumda yapılmadı.
- Standart çalıştırma: `docker compose up --build -d` (açık kullanıcı kararı).
  Compose PostgreSQL kullanır; yerel `demo.sqlite3` ayrı veritabanıdır.
  Mevcut DB'yi veya Docker volume'ünü gereksiz yere sıfırlama.
  Proje henüz geliştirme demosu (`DEBUG=True`).

## Açık iş kuralları: karar verilmiş gibi davranma

Önceki analizin açık soruları hâlâ geçerli. Özellikle:

1. Mal kabul, kalite serbest bırakma ve rezervasyon ayrı olaylar mı; kısmi
   kabul/ret ve iade nasıl işlenecek?
2. Reçete ve malzeme birimleri/dönüşümleri, fire tanımı, iyi ürün–hatalı ürün
   ayrımı ve yeniden işleme nasıl hesaplanacak?
3. Kalıp ve makine kapasitesi, vardiya/mola takvimi, yardımcı personel ve
   aynı anda yapılan işlerin süreleri nasıl paylaşılacak?
4. Onay rolü, finans sınırları, teknik resim/reçete revizyonu ve yürürlükteki
   form kodları ne? FRM.027 ve FRM.040 farklı başlıklarda kullanılıyor;
   FRM.* ile haritadaki F*-* kodlarını kesin eşdeğer varsayma.
5. Gecikmede 3 gün iş günü mü takvim günü mü; kime ve hangi termin üzerinden?
6. ETKA, mevcut üretim tabloları, PDKS ve muhasebe entegrasyonunun kapsamı ne?

Önceki analizde anılan `IMG_5222.jpeg` mevcut üst klasörde bulunmuyor;
görülmüş yeni kaynak gibi alıntılama. Analizdeki öneriler ve bu nottaki teknik
öncelikler işletme tarafından onaylanmış süreç kuralı değildir.

## Önceki teknik devam önerisi (9 Aralık talimatıyla önceliği değişti)

Aşağıdaki sıra önceki teknik öneridir; güncel devam adımı üstteki 9 Aralık bölümündedir.

Geliştirme istendiğinde önce bu notu ve mevcut kodu oku; kullanıcı yeni bir
öncelik vermediyse aşağıdaki öneriyi esas al:

1. İstek belgesinin s.2, 5, 8 ve 28 örnekleri üzerinden ilk dilimi belirle:
   5444 siparişini teknik bilgiler, reçete, ayrı iş emri ve gerçekleşme
   kayıtlarıyla uçtan uca göstermek. 8 ürün/64 metal örneğini koru;
   belgedeki kg ve m² değerlerini adetle karıştırma.
2. Stok kartı/lot, ondalık ölçü birimleri, çok satırlı reçete ve ayrı stok
   hareketi/rezervasyon verisini tasarla; mevcut demoya veri geçişini koru.
   Kalite bekleyen miktarı kullanılabilir stoktan ayıracak yapıyı düşün.
3. Siparişten bağımsız kimliği olan iş emri ve tarih/vardiya/personel/iş
   merkezi/operasyon gerçekleşmesi ekle. Üretim adedi, iyi/hatalı miktar,
   malzeme tüketimi ve süreler yapılandırılmış kayıtlar olsun.
4. Bu verilerden sipariş bakiyesi ve günlük iş emri özetini üret; sonra
   hata/duruş nedenleri, hamurhane ve metal boyama alt işleri, kapasite,
   kalite testleri ve aylık raporlarla genişlet.
5. Firma izolasyonu, yetkilendirme ve işlem tutarlılığını gerçek kullanım
   öncesi ele al. Bu öneri uygulama yetkisi veya verilmiş taahhüt değildir.

İlk dilimin anlamlı kabul kontrolleri: 8 ürünün 64 metali doğru ayırması;
hamur/metal tüketimlerinin ayrı ve birimleriyle kaydı; kısmi vardiya
bildirimlerinin toplanması; onaysız ürünün sevk edilememesi; üretim/tüketim/
sevk bakiyelerinin uzlaşması; diğer firma verisinin erişim sınırları.

## Oturum kapanışında güncelle

Tarihi, tamamlanan değişiklikleri, çalıştırılan kontrolleri ve sonuçlarını,
yeni kararları ve kalan tam adımı güncelle. Öneri kullanıcıca değiştirildiyse
devam planını yeniden yaz. Notu biriken çelişkili günlükler yerine güncel
durumu gösteren bir devir dosyası olarak tut.
