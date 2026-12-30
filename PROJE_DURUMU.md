## 30 Aralık — siparişten sevkiyata rapor düzeltmeleri

İlk bulgular ve güncel kontrol sonuçları ERP_TEST_RAPORU_2026-12-30.md içinde. Kullanıcının isteğiyle 6be5d81 tabanlı uygulama, testler ve geçişler GitHub main yayınına hazırlandı. Ayrıntılı inceleme raporu yerelde tutuluyor. 0028 iş akışı ve eski sevk düzeltmelerinin belge miktarını geri kurma, 0029 kart/formül ölçüm sınırları. Mac yedekleri backups/mac-workflow-20261230/ altında. Arşiv listeleri okundu, tam geri yükleme denenmedi. Compose güncel, DB sağlıklı, giriş 8005 HTTP 200. 2 firma, 6 sipariş, 1 numune korundu. Mevcut DB'de vardiya ve düzeltme yoktu.

Tam yeniden üretimde brüt sarf ve kayıt sırasıyla serbest lot, ilk belgeyi değiştirmeyen sevk iptali, kalite ve yetki kontrolleri, malzeme dengesi, geçerlilik, tedarik kapatma ve işlem tekrarı kontrolleri eklendi. Kg çıktısı net, test numunesi ayrıca düşülmüyor. İşletme sınırları girilmedi. Ürün ve stok kartında ek kurallar varsayılan kapalı. Temel fiziksel değer kontrolü dışında özel ölçüm kabul aralıkları laboratuvar onaylayıcısının tanımına bağlı. Bunlar uygulama tercihleri.

PostgreSQL 120/120 geçti. Ek 200 kombinasyon, altı eşzamanlılık deneyi ve iki uçtan uca akış doğrulandı. Yönetici test istemcisi 12 temel ekran, 5 laboratuvar sekmesi ve 5 sipariş detayına 200 aldı. Tarayıcı görsel testi yapılmadı. Devam adımı, işletmenin kabul aralıklarını ve ek kart koşullarını belirlemesi, tarayıcıda yetkili kullanıcı kabul turu ve Windows otomatik güncelleme günlüğünün doğrulanması. Eski rapor bölümleri düzeltme öncesine aittir.

## 24 Aralık — Windows otomatik güncelleme 404 nedeni ve depo görünürlüğü

Windows `guncelleme.log` ekran görüntüsünde iki denemede GitHub commit API'si
404 döndü. `gh repo view` ile depo `PRIVATE` doğrulandı. Güncelleyici anonim
istek gönderiyordu; özel depo anonim erişimde 404 döndürdüğü için otomatik
güncelleme önceki haliyle çalışmıyordu. Kullanıcı depoyu herkese açmayı
açıkça seçti. Görünürlük `gh repo edit ... --visibility public` ile `PUBLIC`
yapıldı. Ön kontrol: `.env`, yedek, SQLite, dump veya anahtar dosyası Git'te
izlenmiyor; ilgili dosyaların Git geçmişi de boş. Compose'daki `local-demo`
veritabanı parolası kaynak kodda mevcut, port DB için dışarı açılmıyor.

Doğrulama: anonim GitHub commit API HTTP 200 ve beklenen `bc71a6d` SHA;
anonim zipball indirildi, arşiv bütünlüğü temiz, `compose.yaml` ve
`core/settings.py` içinde. Windows'ta güncelleme işlemi henüz yeniden
gözlenmedi. Sonraki adım Windows'ta açık uygulamanın 5 dakikalık sonraki
denemesini bekleyip `guncelleme.log` içinde `Guncellendi:` kaydını ve firma
oluştur sayfasının güncel görünümünü doğrulamak. Eğer aynı hata sürerse
Windows ağ/proxy durumu ve güncelleyici logu incelenecek.

## 20 Aralık — görünüm şikâyeti kontrolü

Safari yerel /firma/1/ sayfasında yeni HTML ile eski yeşil CSS kullanıyordu.
Command+Option+R ile önbelleksiz yenileme yapıldı. Ekran görüntüsünde yeni
mavi/lacivert tasarım, sol menü ve düzenli sipariş tablosu doğrulandı.
Bu şikâyet tarayıcı önbelleğinden kaynaklandı ve açık sekmede çözüldü.

Yerel HTTP /static/erp.css içeriği kaynak ve konteyner staticfiles dosyasıyla
birebir aynı. CSS güncel lacivert/mavi ERP kabuğunu içeriyor. Giriş şablonu
yalın form olarak kalıyor, uygulama içi base şablonu üst çubuk ve sol menü
kullanıyor. Kullanıcının açık adresi ve gördüğü ekran henüz bilinmiyor.
Tarayıcı görünümü incelenmedi, önbellek kaynaklı olduğu kesinleştirilmedi.
Sonraki adım kullanıcının açık adresini ve hangi sayfayı kastettiğini belirlemek.

## 20 Aralık — Mac güncel Docker dağıtımı tamamlandı

Kullanıcının isteğiyle PostgreSQL ve medya backups/mac-update-20261220/
altına yedeklendi. Arşiv listeleri doğrulandı, tam geri yükleme denenmedi.
docker compose up --build -d başarılı. 0025 dahil tüm core migration'ları
uygulandı. Altı sipariş korundu. PostgreSQL healthy, web Up, yerel /giris/
HTTP 200. PostgreSQL test veritabanında 106/106 test geçti.
Yönetici test istemcisiyle iki firmada ürün ve reçete sayfaları 200.
Laboratuvar mevcut firma ayarlarında kapalı, bu nedenle 404 dönüyor.
Firma seçimleri değiştirilmedi. Tarayıcı görsel kontrolü yapılmadı.

Compose portu ERP_BIND_IP ile ayarlanabilir hale getirildi, varsayılan
127.0.0.1. Uzak sunucuda yeniden dağıtım öncesi ERP_BIND_IP eski Tailscale
adresiyle ayarlanmalı. Mac .env içine kalıcı gizli anahtar eklendi.
Önceki DB'de kullanıcı tablosu yoktu. İlk admin hesabı oluşturuldu, parolası
Git dışında backups/mac-update-20261220/giris.txt dosyasında (izin 600).
Sonraki adım admin ile giriş ve firma modül ayarlarından ihtiyaç duyulan
Laboratuvar modülünü etkinleştirme. Kaynak PDF'ler yeniden okunmadı.

## 20 Aralık — Mac Docker durum kontrolü

Yerel web Up, PostgreSQL healthy. 127.0.0.1:8000 yönlendirmeyle /firma/1/
üzerinde HTTP 200 verdi. Compose dosyasındaki 100.118.175.105:8000/giris/
de HTTP 200 verdi. Yerel web konteyneri 9 gün önce oluşturulmuş, güncel
kodun çalışmadığı doğrulandı. Yerel web konteynerinde son core migration
0003 ve uygulanmış. Mac deposunda 5d69b02 ile 0025 mevcut. Dockerfile kodu
build sırasında kopyalıyor. Başlatma, build, migration veya test paketi çalıştırılmadı.
Sonraki yerel build öncesi Mac için port bağlama adresini kontrol et ve
yerel veriyi yedekle.

## 20 Aralık — Mac üzerinde GitHub güncellemesi

Yerel main dalı temizken git pull --ff-only ile 14c24b1'den 5d69b02'ye
ilerledi. 113 dosya değişti. HEAD ile origin/main arasında commit farkı
yok. Bu oturumda test, Docker, migration ve HTTP kontrolü yapılmadı.
PDF'ler yeniden okunmadı. Aşağıdaki dağıtım sonuçları bu Mac için
doğrulanmadı. Sonraki çalıştırmada yerel veriyi yedekleyip Docker Compose
ile başlat, migration durumunu, servisleri ve HTTP yanıtını kontrol et.

## 20 Aralık — laboratuvar modülü ilk dilimi

Kullanıcı, ayrı Laboratuvar modülünde numune kaydı, test sonucu, kabul/ret ve
onaylanan numuneleri birleştirince tek lot numarası istedi. Oransal lot
hesabından vazgeçildi. `LabSample`, `LabTestResult`, `LabSampleLot` modelleri
ve `laboratory` modül rotası eklendi. Numune/sonuç girişi laboratuvar teknisyeni
rolüne; karar ve lot birleştirme laboratuvar onaylayıcısı rolüne bağlı. Firma
yöneticisi ve superuser bu işlemleri yapabilir. Her hareket audit günlüğüne
yazılır.

Onay için en az bir test ve başarısız olmayan tüm testler gerekir; ret gerekçesi
zorunludur. Aynı malzeme/ürün ve birimdeki onaylı numuneler tek `LAB-...` lot
kodu altında birleştirilebilir. Kaynak tedarikçi/lotlar farklı olsa bile her
numune üzerinde izlenebilir ve lotun toplam miktarı numunelerin toplamıdır.
Laboratuvar lotu stok bakiyesi yaratmaz. Numune/rol modelleri 0024, satın alma
kaynak modeli ve eski taleplerin veri doldurması 0025 migration'ında.

**Doğrulama.** `manage.py check`, migration drift kontrolü ve diff kontrolü
temiz. Yeni laboratuvar testleri 7/7; tüm SQLite test paketi 106 geçti, 6
PostgreSQL eşzamanlılık testi SQLite üzerinde atlandı. Testler rol/modül
engelleri, test ve ret koşulları, toplam miktar, kaynak izi ve satın alma
aktarımı ile mal kabulü kapsadı.

**Canlı dağıtım ve doğrulama.** Kullanıcı onayından sonra Docker erişimi
sağlandı. Migration öncesi yedek `/home/halil/erp-snapshots/laboratory25-20261220/`
altına alındı: PostgreSQL custom dump 153 KB (`pg_restore -l` ile okunabilir)
ve medya arşivi 85 KB (`tar -tzf` ile okunabilir). Compose imajı yeniden build
edilip web servisi güncellendi; `erp_db` ve `erp_media` volume'leri korundu.
0024 ve 0025 başarıyla uygulandı. Canlı PostgreSQL üzerinde tam test paketi
106/106 geçti; test veritabanı temizlendi. PostgreSQL healthy, web Up ve
`http://100.118.175.105:8000/giris/` HTTP 200. Dağıtım sonrası canlı sayımlar
2 firma, 3 sipariş, 3 ürün, 2 satın alma talebi, 0 teslim ve 0 laboratuvar
numunesi; 2 eski satın alma talebinin şirket/malzeme kaynak alanları dolu.
Üretim verisine test kaydı eklenmedi. Yapılandırılmış port Tailscale arayüzüne
bağlı; genel internet arayüzüne bind edilmedi.

**Satın Alma aktarımı.** Kullanıcı iki yolu da istedi. `PurchaseRequest`
sipariş gereksinimi zorunluluğundan genişletildi: mevcut sipariş talebine
laboratuvar lotu kalite bağı olarak eklenebilir; veya miktar ve tarih ile
bağımsız satın alma talebi açılabilir. Her iki yolda `lab_lot` bağı korunur ve
her lot yalnız bir kez aktarılır. Bağımsız talepler mevcut satın alma listesi,
tedarikçiye sipariş ve mal kabul/giriş kalite akışında işlenebilir; kabul edilen
miktar serbest stok lotuna girer, sipariş gereksinimine bağlı rezervasyon
oluşturmaz. Siparişe bağlı talebin kabulü ise ilgili ihtiyaca ayrılır.
Migration 0025 mevcut taleplerin firma ve malzeme alanlarını mevcut
`MaterialRequirement` kaydından geriye dönük doldurur; eski sipariş bağlantısı
korunur.

**Satın Alma doğrulaması.** Laboratuvar testleri 7/7; tam paket 106 geçti ve
PostgreSQL'e özel 6 test SQLite üzerinde atlandı. Yeni testler her iki aktarım
yolunu, mükerrer aktarım engelini ve bağımsız talebin satın alma, teslim ve
giriş kalite kabulüyle serbest stok lotuna ulaşmasını doğruluyor.

**Dağıtım durumu.** Migration ve servis doğrulaması tamamlandı. Tarayıcıda
görsel kabul turu ayrıca yapılmadı; route ve şablon davranışları PostgreSQL
test istemcisiyle doğrulandı. Bu modül için kalan işler zorunlu ölçüm planı ve
tolerans revizyonları ile numune aşama türlerinin modellenmesidir; bunlar bu
dilimin kapsamında değil.

## 20 Aralık — ilk laboratuvar analizi (güncel durum üstte)

Kullanıcı ayrı Laboratuvar modülünde numune girişi, test sonuçları, onay/ret,
lot ve test sonucu izlenebilirliği ve onaylı numunenin Satın Alma'ya aktarımı
istedi. Mevcut `Receipt` yalnız miktar kabul/ret ve gerekçe tutuyor; test
karakteristiği/ölçüm modeli yok. `PurchaseRequest` zorunlu olarak siparişe ait
`MaterialRequirement`'a bağlı. Numune onayının mevcut satın alma talebine kanıt
mı olacağı, yoksa siparişten bağımsız yeni talep mi yaratacağı net değil.
“Oransal lot numarası” ifadesinin anlamı ve numune kaynağı da açıklama bekliyor.

Bu not, üstteki uygulama kararından önceki analiz adımını kaydeder. Güncel
modeller, satın alma seçenekleri, testler ve dağıtım durumu üstteki
“laboratuvar modülü ilk dilimi” bölümündedir.

## 20 Aralık — kullanıcı bazlı modül yetkileri ve işlem günlüğü

Kullanıcı her firma kullanıcısına ayrı modül izni ve işlemsel rol verilmesini,
her iş hareketinde kullanıcı ve hedef kaydın izlenmesini istedi. Firma düzeyi
modül açma/kapama üzerine `Membership.enabled_modules` eklendi. Kullanıcı
modülleri firma modüllerinin kesişimi olarak çözülüyor; kullanıcı grant'i
firma modülü kapalıyken erişim açamıyor. Legacy üyeliklerde alan `NULL` kalır
ve önceki erişim davranışını (firma modüllerinin tümü) korur. Firma yöneticisi
Kullanıcı yetkileri ekranından mevcut hesapları firmaya ekleyip izinleri
değiştirebilir. Roller: firma yöneticisi, giriş kalite, ürün kalite, üretim,
sevkiyat, satın alma onayı, stok/lot yönetimi ve mal kabul teslimi. Firma
yöneticisi bu rolleri devralır; son firma yöneticisi kendini kaldıramaz.
Satın alma talebini tedarikçiye siparişe dönüştürme, stok/lot yazma ve mal
kabul teslimi ilgili role bağlı; satın alma onaylayıcısı ayrı atanabilir.

`AuditEvent` append-only uygulama günlüğü authenticated write isteklerini ve
ek dosya indirmelerini firma, kullanıcı adı, işlem etiketi, hedef kayıt,
zaman, HTTP sonucu ve işlem sonucu ile saklar. Bazı işlemlerde miktar, ret
gerekçesi, tedarikçi veya modül/rol öncesi-sonrası da saklanır. Formun ham
alanları ve şifreler kaydedilmez. Firma yöneticisi İşlem kayıtları ekranından
kullanıcıya göre filtreler; Django yönetiminde kayıtlar salt okunur. Form
doğrulaması veya yetki reddi durumları da loglanır; form ekranında kalan
sonuçsuz istekler tamamlanmış işlem diye işaretlenmez. Uygulama ekranlarından
silme/düzenleme sunulmaz.

Migration 0020–0023 şema eklemeleridir; mevcut firma, üyelik, iş kaydı ve
dosyalar korunmuştur. Dağıtım öncesi yedek `/home/halil/erp-snapshots/accessaudit20/`
altında. Canlıda 2 firma, 0 üyelik, 3 sipariş, 3 ürün, 1 reçete vardı; yayın
sonrası sayılar aynı, audit tablosu ilk dağıtımda boş (testler ayrı test DB'si
kullandı). Bu nedenle mevcut canlı kullanıcılara bağlı yeni yetki satırı yok;
superuser erişimi devam eder ve normal kullanıcılar yönetim ekranından mevcut
hesap olarak firmaya eklenebilir.

**Doğrulama.** `manage.py check`, migration drift kontrolü ve `git diff --check`
temiz. SQLite'ta 99 test geçti, 6 PostgreSQL eşzamanlılık testi atlandı.
Canlı Compose PostgreSQL üzerinde 99/99 test geçti. Kullanıcı yetkileri ve
işlem günlüğü ekranları Firefox ile açıldı; dar ekranda yatay taşma olmadı.
Günlükte sipariş oluşturan, reçete oluşturan ve satın alma onayı veren kullanıcı
ile hedef kayıt eşlemesi ayrı testlerle doğrulandı. Servis HTTP 200, DB healthy.
Tek seferlik dağıtım cron girdisi kaldırıldı.

**Sınır.** Şirket hesabını açma/şifre üretme kullanıcı yetkileri ekranında yok;
yalnız mevcut yerel kullanıcı hesabı firmaya eklenir. Audit kapsamı iş yazma
istekleri ve sipariş eki indirmeleridir; sıradan liste görüntülemeleri audit
event değildir. `AuditEvent` uygulama arayüzünde değiştirilemez; işletim
sistemi/DB yöneticisinin doğrudan DB müdahalesine karşı kriptografik
değişmezlik veya harici log arşivi bu dilimde yok.

## 20 Aralık — siparişten sevkiyata senaryonun yeniden incelemesi

Kullanıcı, akışın baştan sona yeniden incelenmesini ve düzeltme fırsatlarının
çıkarılmasını istedi. Ürün, reçete, sipariş, planlama, lot/rezervasyon, satın
alma, mal kabul/kalite, iş emri, vardiya tüketimi, ürün onayı ve sevkiyat
kodları ile bunların testleri yeniden karşılaştırıldı. Bu oturumda iş kuralı
ve canlı veri değiştirilmedi; aşağıdaki sıralama öneridir, onaylanmış şirket
kararı değildir.

**P0 — ret sonrası yeniden üretim malzeme tüketimi.** `corrections.correct`
kalite reddinde onaylı ve net üretilen adedi azaltıyor, fakat önceki
`MaterialUse` kayıtlarını ve `MaterialAllocation.consumed` toplamını geri
almıyor. `production.consume` ise yeni tüketimi net üretilen miktara göre
kümülatif hedefliyor. 8 ürünün reçete sarfı 64 birimken 8 ürün üretilip 2'si
reddedildikten sonra yeniden 2 üretimde hesaplanan hedef yine 64'tür; 64 zaten
tüketilmiş olduğu için yeniden üretim sıfır ek sarfla kaydedilebilir. Yeniden
üretim 2'den küçük bir parti olursa negatif bakiye kontrolü kaydı engelleyebilir.
Mevcut `test_reject_rework_and_reapprove_ship` yeni vardiya/onayı/sevki
doğruluyor, fakat sarf hareketlerini kontrol etmiyor. Önce brüt üretim,
hurda/ret, yeniden işleme ve net kabul sayaçları ile sarf kayıtlarının hangi
denemeye ait olduğunu modellemek; normal ret, hurda, yeniden işleme ve ek
sarfı ayrı test etmek gerekir.

**P1 — ürün/reçete yönetiminde düzenleme kilidi.** Ekranlar ayrı olsa da Ürün
sayfası esasen oluştur/listele; ürün düzenleme ve pasife alma işlemi yok.
Reçetede taslak oluşturma ve bileşen ekleme var, ancak taslak bileşenini
düzenleme/silme ve revizyonu çoğaltma akışı yok. Ürün–reçete bağlantısı
eklenebiliyor ama düzenleme/kaldırma yok. Veritabanındaki tek varsayılan
bağ kısıtı üründe tarih aralığından bağımsız tek bir varsayılana izin veriyor;
ekran önceki bağı kaldırmadığı için varsayılan reçeteyi değiştirme normal
kullanıcı akışında mümkün değil. Ürün alanları ve reçete alanları ayrılmış
olsa da bu CRUD/lifecycle tamamlanmadan günlük kullanıma hazır sayılmaz.

**P1 — lot, depo ve stok defteri.** Yeni `MaterialLot` ile eski demo `Lot`
ayrı bakiye tutuyor. Uzlaştırma ekranı ayrımı gösteriyor; ortak hareket defteri,
depo/konum, sayım ve gerekçeli düzeltme, iade ve karantina hareketi yok.
Malzeme-lot kodunun firma içinde tekilliği zorunlu değil; tekrarlar raporda
uyarı olarak çıkıyor. Mal kabul her teslim satırı için lot kaydı açtığından
aynı fiziksel tedarikçi lotunun iki teslimde tekrar kullanılması ayrı stok
kayıtları oluşturabilir. Kod/tekillik kuralı ve kısmi teslim lot davranışı
netleştirilip hareket defteri geçişi yapılmalı; eski stoklar otomatik
birleştirilmemeli.

**P1 — işlem yetkileri.** Firma üyeliği modüllere erişim sağlıyor; stokta
malzeme/lot açma, sipariş planında rezervasyon veya satın alma talebi ve mal
kabul teslim kaydı için ayrı depo, planlama, satın alma ve kabul rolleri yok.
Giriş kalite, son kalite, üretim bildirimi ve sevk için ayrı yetkiler var.
Canlı işletmede tüm üyelere stok/tedarik hareketi yazma hakkı vermemek için
modül erişiminden bağımsız işlem rolleri ve denetim kaydı tasarlanmalı.

**P1 — sipariş ve revizyon izi.** Sipariş tek ürünlü; müşteri kartı/adres,
teklif, fiyat/para birimi, çok satır, onay, değişiklik revizyonu, iptal ve
kısmi kapama yok. Teknik ürün ölçüleri Product üzerindeki sürümlü spesifikasyon
yerine Order alanlarında; sipariş ile ürün revizyonu arasında kayıtlı bağ yok.
Planlamaya aktarımda malzeme ihtiyacı kopyalanıyor, ancak sipariş/iş emri
ürün-reçete-revizyon bağı için tam, görüntülenebilir teknik snapshot ve
değişiklik etki akışı bulunmuyor. İlk olarak ProductRevision ve OrderLine
tasarımı yapılmalı; mevcut siparişlerin geriye dönük anlamı korunmalı.

**P2 — plan, satın alma ve operasyon kapıları.** İhtiyaç reçete hesabıyla
çıkarılıyor; otomatik MRP, çok seviyeli reçete, birim dönüşümü ve alternatif
malzeme yok. Rota/operasyonlar serbest metin; tamamlanmamış operasyonların iş
emri ön koşulu olup olmadığı kodda belirlenmiyor. Bu kural firma/ürün bazında
yapılandırılmalı. Satın alma talebi sipariş ihtiyacına bire bir bağlı, tedarikçi
kartı/teklif karşılaştırması, fiyat, para birimi ve finans onayı yok. Kabul
miktarı mevcut ihtiyacı aşamıyor; fazla teslimin serbest stoğa girip girmeyeceği
iş kuralı olarak çözülmeli.

**P2 — kalite ve sevkiyat.** Giriş kalite miktarı kabul/ret ve gerekçe tutuyor;
karakteristik/tolerans, ölçüm planı, kusur kodu, karantina ve DÖF yok. Son
kontrolde vardiya adedi onaylanıyor; sevk belgesi referansı serbest metin.
Sevkiyat başlığı/satırları, palet/etiket ve ürün lot/seri eşlemesi, taşıyıcı,
teslim kanıtı, sevk sonrası iade ve kalite disposition'ı yok. Sevk iptali
mevcut sayaç/hareket düzeltmesi; fiziksel geri kabul/stok girişiyle aynı şey
değil ve arayüzde ayrıştırılmalı.

**Önerilen sıra.** (1) Ret/yeniden işleme ve gerçek sarf modelini tasarla, test
et ve mevcut hareketleri bozmadan uygula. Şirketin hurda mı yeniden işleme mi,
ek sarf ve yeniden onay kurallarını belirle. (2) Tek stok kaynağına geçiş için
hareket defteri, depo/konum, lot benzersizliği ve sayım/düzeltme tasarımı yap;
iki stok yapısını uzlaştırmadan birleştirme. (3) Ürün düzenleme/lifecycle,
ProductRevision, reçete kopyala-yeni-revizyon ve ürün-reçete bağı yönetimini
tamamla. (4) Çok satırlı sipariş, onay/revizyon/iptal ve sipariş snapshot'ı.
(5) Kalite planı ve sevk/iadeyi belgeli hale getir. (6) Tedarikçi/teklif,
finans onayı, rota ve kapasite. Önce üretim/stok doğruluğu, sonra geniş ERP
kapsamı.

**Bu incelemede yapılmayanlar.** Kod, test veya canlı sistem değiştirilmedi;
test paketi yeniden çalıştırılmadı. P0 bulgusu kaynak kod ve mevcut test
kapsamından tespit edildi, burada canlı iş kaydıyla deney yapılmadı. Özdekan'a
özel iş kuralları genelleştirilmeden sabitlenmemeli.

## 19 Aralık — ürün ve reçete modüllerinin ayrılması

Kullanıcı ürün ile reçetenin ayrı kavramlar olmasının yanında ayrı modüllerde
yönetilmesini istedi. Uygulama artık firma ayarlarında `Ürünler` ve `Reçeteler`
seçeneklerini ayrı sunuyor. Ürün kartları `/urunler/`, bağımsız reçete kartları,
bileşenleri ve ürün-reçete bağlantıları `/receteler/` ekranında. Ürün modülü
kapalıyken yeni sipariş/ürün girişi engelleniyor; reçete modülü kapalıyken
reçete yönetimi ve siparişi reçeteyle planlamaya gönderme engelleniyor.
Modüller birbirinden bağımsız açılıp kapatılabiliyor; ürün-reçete bağı yalnızca
iki alanın beraber kullanıldığı zaman gösteriliyor. Malzeme kartı ve lot girişi
stok modülünde kalıyor. Eski firma ayarlarında kayıtlı `catalog` anahtarı için
0019 veri migration'ı onu `products` ve `recipes` olarak dönüştürüyor; çalışma
zamanı uyumluluk katmanı da geçişte iki alanı etkin sayıyor. İş kayıtlarına ve
dosyalara dokunulmuyor.

`manage.py check` ve migration drift kontrolü geçti. SQLite testlerinde 97 test
geçti; PostgreSQL'e özgü 6 eşzamanlılık testi SQLite'ta atlandı. Canlı dağıtım
öncesi PostgreSQL custom dump ve media arşivi alınıp doğrulandı:
`~/erp-snapshots/modsplit19/`. Compose build ve 0019 migration başarılı; DB
healthy, web servisi Up, giriş HTTP 200. Canlı PostgreSQL üzerinde 97/97 test
geçti (eşzamanlılık testleri dahil). Migration öncesi/sonrası sayımlar 2 firma,
3 ürün, 1 reçete ve 3 sipariş olarak korundu. İki firmanın `catalog` ayarı hem
`products` hem `recipes` oldu; diğer modül seçimleri aynı kaldı. Firefox ile
ürün, reçete ve firma modülleri sayfaları 1440 ve 390 px boyutlarında açıldı;
başlıklar ve ana içerik bulundu, yatay taşma oluşmadı. Test verisi canlıya
eklenmedi, yalnızca okuma yaptık. Tek seferlik dağıtım cron girdisi kaldırıldı.

**Sonraki tam adım.** Ürün teknik revizyonu (`ProductRevision`) ve çok kalemli
sipariş (`OrderLine`) tasarımını mevcut tek ürünlü siparişlerle uyumlu kur;
ürün kartından değişen teknik değerlerin sipariş anlık görüntüsünü koru. Sonra
reçete revizyonunu çoğaltıp yeni taslak açma akışını geliştir. Daha sonraki
adımlar `URUN_RECETE_MIMARISI.md` ve yol haritasında sıralı.

## 18 Aralık — ürün ve reçetenin ayrıştırılması kararı

Kullanıcı, ürünün ayrı; reçetenin de kendi başına bir varlık olması ve
aralarındaki ilişkilerin daha detaylı kurulması gerektiğini belirtti. Bu,
önceki “ürüne varsayılan reçete / siparişe özel satır” düzenini daha bağımsız
ürün ve reçete kartlarına genişleten güncel tasarım yönüdür.

`URUN_RECETE_MIMARISI.md` içinde hedef ve geçiş ölçütleri tanımlandı. İlk kod
dilimi de uygulandı: Product artık SKU, grup, satış birimi, açıklama ve aktif
durumu taşır. Bağımsız Recipe kartı kod/tür/revizyon/durum/baz çıktı alanlarına;
RecipeComponent malzeme, miktar ve fire yüzdesine; ProductRecipe ürün ile
bağımsız reçete arasındaki varsayılan/alternatif ve geçerlilik bağına sahiptir.
Sipariş oluştururken ilişkilendirilmiş yürürlükteki reçete seçilir; ürün
varsayılanı varsa önerilir. Siparişe özel reçete kaydı, sipariş kodlu yeni bir
Recipe revizyonu yaratır. Planlama seçili bağımsız reçetenin bileşenlerini
ihtiyaçlara dönüştürür. Yürürlükteki reçetenin bileşenleri form üzerinden
düzenlenemez; yeni revizyon açılır.

Migration 0017 eski ürün reçetelerini bağımsız reçetelere, sipariş özel
satırlarını sipariş reçete sürümüne kopyalayıp Order.selected_recipe bağını
kurdu. Aynı malzemenin eski tekrar satırları toplam miktarları korunarak tek
bileşende birleştirilir. Eski `RecipeLine` ve `OrderRecipeLine` tabloları
silinmedi; uyumluluk ve geri dönüş karşılaştırması için duruyor. Migration
0018 Product SKU/grup/birim/açıklama/aktif alanlarını ekledi. Yeni sipariş
özel reçeteleri için `OrderRecipeLine` hâlâ geçiş aynası olarak tutuluyor;
sonraki temizlikte kaldırılabilir.

**Doğrulama ve canlı.** Ön yedek `~/erp-snapshots/productrecipe18` altında;
PostgreSQL ve media arşivi doğrulandı. Firma dışı eski reçete satırı sayıları
0. Yedeğin geçici PostgreSQL kopyasına 0017–0018 uygulandı; 2 firma, 3 ürün,
3 sipariş, 2 eski ürün reçete satırı, 1 bağımsız reçete, 1 bağımsız bileşen,
1 ürün bağı ve 2 seçili sipariş görüldü. Geçici DB temizlendi. SQLite testleri
96/96 geçti (SQLite'a özgü 6 eşzamanlılık testi atlandı); PostgreSQL kopyasında
96/96 geçti. `manage.py check`, migration drift kontrolü ve diff kontrolü temiz.
Canlı Compose üzerinde 0017–0018 uygulandı; PostgreSQL healthy, web Up,
HTTP 200. Canlıda 2 firma, 3 ürün, 3 sipariş ve aynı yeni reçete/bağ sayıları
korundu. Beş ekran 1440 ve 390 px tarayıcı boyutlarında geçti. Test siparişleri
canlıya eklenmedi. Eski reçete satırları toplamı ve yeni bileşen toplamı
1.220,000 olarak eşleşti. Dağıtım ve doğrulama cron işleri kaldırıldı.

**Kalan ürün ayrıntısı.** Ürün ana kartı alanları ayrıldı; fakat ürün teknik
spesifikasyonunun ayrı sürüm kaydı henüz yok. Ebat/tip/hacim gibi mevcut
alanlar Order üzerinde kalıyor; sonraki dilimde ProductRevision ve sipariş
teknik snapshot bağı kurulmalı. Siparişler hâlâ tek ürünlü; OrderLine henüz
yok. Üretim rotası, reçete sürümünü değiştirmeden yönetilecek ayrı model
olarak tasarımda, kodda değil. Aktif reçetede düzenleme yerine yeni sürüm
oluşturma akışının yönetim ekranı da geliştirilmeli.

**Tam devam adımı.** ProductRevision ve OrderLine tasarımını ürün teknik
alanları, siparişe özel teknik sapma ve mevcut tek ürünlü siparişlerle
uyumlu kur; yeni reçete modellerinde düzenleme yerine kopyala-yeni-revizyon
işlemi ekle. Bundan sonra eski reçete tablolarının kaldırılması için ayrı,
karşılaştırmalı migration planı hazırla. Kabul ölçütleri
`URUN_RECETE_MIMARISI.md` dosyasındadır.

## 18 Aralık — siparişten sevkiyata mevcut senaryo analizi

Kullanıcı sipariş başlangıcından sonrasındaki tüm akışın olması ve eksik
olması gerekenler bakımından incelenmesini istedi. Bu inceleme mevcut kod,
şablonlar, testler, FIRMA_KILAVUZU.md, YOL_HARITASI.md ve bu durum dosyasındaki
önceki süreç notları üzerinden yapıldı. `/home/halil` altında Özdekan'ın
orijinal süreç PDF'leri bulunmadı; bulunan PDF'ler yerel yapay zekâ test
dosyalarıdır ve ERP kaynağı olarak kullanılmadı. Canlı veriye yazılmadı,
kod/test/deployment çalışması yapılmadı.

**Kodda bulunan akış.** Satışta tek ürünlü sipariş, müşteri metni, adet,
termin, firma bazlı özel alanlar, teknik detay/dosya ve ürün varsayılanı ya da
sipariş özel reçetesi var. Planlamaya geçiş reçeteyi ihtiyaç satırlarına
kopyalıyor. İhtiyaçlar lotlardan kısmi/tam ayrılabiliyor veya siparişe bağlı
satın alma talebine dönüştürülebiliyor; mal kabul ve giriş kalite kabul/ret
ile ayrılan stoğu oluşturuyor. Kalıp ve serbest metin operasyonları plan
ekranında tutuluyor. Hazırlık kontrolünden sonra sipariş başına bir numaralı
iş emri açılıyor. Vardiya üretimi reçete tüketimini hesaplıyor; ek fire
serbest lot ve gerekçeyle kaydediliyor. Ürün adedi vardiya satırlarında
kısmi onaylanıp sevk edilebiliyor. Ürün reddi ve sevk düzeltmesi için
gerekçeli kayıtlar var.

**Önemli bulgu — yeniden üretim tüketim bakiyesi.** `production.consume`,
normal reçete tüketimini siparişin o anki net üretilen adedine orantılıyor.
Ret işlemi `Order.produced` değerini düşürüyor fakat önceki `MaterialUse` ve
allocation tüketimini geri almıyor. Örnek: 8 ürün için 64 sac tüketildikten
sonra 2 ürün reddediliyor; yeniden 2 ürün üretilirken kümülatif hedef tekrar
64 sac olur ve daha önceki 64 tüketim nedeniyle yenileme üretimine ilave sac
hareketi yazılmaz. Mevcut testler yeniden üretim adedini/onayını doğruluyor,
bu malzeme bakiyesini doğrulamıyor. Bu, üretim ve stok maliyeti doğruluğunu
etkileyen bir iş kuralı açığıdır; gerçek stokla kullanımdan önce düzeltilmeli.

**Senaryodaki eksikler ve sınırlar.**

- Sipariş: tek ürün ve tek adet alanı; müşteri kartı/teslimat adresi, teklif,
  sipariş satırları, fiyat/para birimi, onay, revizyon, iptal ve kısmi sipariş
  kapama yok. Planlamaya gönderimden sonra teknik alanlar kilitleniyor; kontrollü
  revizyon/etki analizi bulunmuyor.
- Planlama: reçete × sipariş miktarı temel ihtiyaç çıkarımı var; otomatik MRP,
  çok seviyeli reçete/rota, fire toleransı ve birim dönüşümü yok. Kalıp
  gerekliliği sistemce belirlenmiyor. Operasyonlar açık kalsa da iş emri
  açılabiliyor; bunun isteğe bağlı planlama mı zorunlu ön koşul mu olduğu
  firma bazında yapılandırılmıyor.
- Stok/satın alma: eski demo stoğu ile yeni lot stoğu ayrı. Hareket defteri,
  depo/konum, sayım ve düzeltme, bloke/karantina, iade ve genel serbest stok
  kabulü yok. Talep sipariş ihtiyacına bire bir bağlı; tedarikçi kartı, teklif
  kıyaslama, çok satırlı satın alma siparişi, fiyat ve finans onayı yok.
  Eski tek malzemeli demo işlemleri, ürüne eski Lot bağlı sipariş detayında
  ayrıca görünmeye devam ediyor; yeni planlama ile aynı sipariş için iki
  alternatif işlem yolu oluşabilir.
- İş emri/üretim: her sipariş için tek açık iş emri ve tam sipariş hedefi var;
  sipariş satırı/operasyon bazında bölme yok. Makine, personel ve vardiya
  serbest metin; zaman planı tek isteğe bağlı aralık. Normal tüketim gerçekleşen
  ölçüm değil reçete oranından türetiliyor. Duruş, hata kodu, iyi/hatalı adet,
  yeniden işleme rotası ve gerçek sarf farkı kaydı yetersiz.
- Kalite: vardiya miktarını onaylama ve gerekçeli ret var. Girdi/ara/son
  kontrol planı, ölçüm karakteristiği ve tolerans, laboratuvar test sonucu,
  kusur kodu, karantina, DÖF ve ret dispozisyonu yok. Sevk edilmiş ürünün
  kalite reddi/iadesi akışı tanımlı değil.
- Sevkiyat: onaylı vardiya miktarı kısmi sevk edilebiliyor; belge referansı
  serbest metin. Sevkiyat başlığı/satırları, palet/etiket, ürün/lot/seri
  izlenebilirliği, koli/adet/ağırlık/ölçü, taşıyıcı, teslim kanıtı ve satış
  faturası/iade bağlantısı yok.
- Yönetim: vardiya ve bazı stok/satın alma listeleri raporlanıyor. Sipariş
  kârlılığı, maliyet/işçilik/enerji, termin performansı, WIP yaşlandırma,
  kalite maliyeti ve muhasebe/ERP entegrasyonları yok.

**Önerilen sıra — henüz uygulanmış karar değildir.** (1) Önce ret/yeniden
üretim için brüt üretim, net kabul, ret/fire ve ek malzeme tüketimini ayrı
uzlaştıran model ve test; (2) stok hareket defteri ve iki stok yapısı için
geçiş/uzlaştırma; (3) sipariş satırı, kontrollü revizyon/iptal ve sevkiyat
belgesi; (4) kalite planı, kusur ve yeniden işleme dispozisyonu; (5) tedarikçi,
teklif, finans onaylı satın alma; (6) rota/operasyon bazlı kapasite ve raporlar.
Gerçek kurallara karar verirken özellikle ret ürünün hurda mı yeniden işleme
mi olacağı, sarfın hangi kayıttan düşeceği, fazla kabulün serbest stoğa girip
girmeyeceği, operasyonların iş emri ön koşulu olup olmadığı ve sevk sonrası
ürün düzeltmesinin nasıl yapılacağı işletmeyle belirlenmeli.

**Belge düzeltmesi.** FIRMA_KILAVUZU.md içindeki üretim bölümünde ret ve
düzeltme henüz yok diyen eski cümle güncellendi. Kodda ret/yeniden üretim
sayacı var; yukarıdaki malzeme tüketim açığı nedeniyle uçtan uca güvenli
yeniden işleme henüz tamamlanmış kabul edilmiyor. Test paketi bu analiz
oturumunda çalıştırılmadı.

## 18 Aralık — ERP arayüz temasının düzenlenmesi

Kullanıcı genel görünümün daha profesyonel ve ERP programına benzer olmasını
istedi. Üst çubuk, sol modül menüsü, firma çalışma alanı, sayfa başlığı ve
içerik kabuğu ortak bir düzene alındı. Sipariş ve bağımsız çalışma alanı
şablonları bu düzene geçirildi; lacivert/mavi kurumsal renkler, tablolar,
formlar ve dar ekran yerleşimi için `core/static/erp.css` güncellendi.

**Doğrulama ve yayın.** `manage.py check` ve `collectstatic --noinput` geçti;
`git diff --check` boş çıktı. Tarayıcı kabul betiği beş ERP sayfasını 1440 px
ve 390 px genişliklerde açtı; yatay taşma olmadı ve tüm kontroller geçti.
CSS'nin canlı sürümde güncel olduğu HTTP üzerinden doğrulandı. Docker dağıtımı
sonunda PostgreSQL healthy, web Up, HTTP yanıtı erişilebilir ve sipariş sayısı
3 olarak kaldı. Tema değişikliği için tüm Django test paketi çalıştırılmadı.
Yalnızca görüntüleme düzeni değişti; iş akışı/veri değişikliği yok.

## 18 Aralık — ürün varsayılanı ve siparişe özel reçete

Kullanıcı reçetenin ürün varsayılanı olabileceğini, sipariş veya ürüne özel
de tanımlanabilmesini istedi. Önceki proje notu ve mevcut reçete/planlama
kodu okundu. Ürün reçetesi varsayılan kalır. OrderRecipeLine ile sipariş
özel satırları eklendi. Firma yöneticisi sipariş satış aşamasındayken farklı
malzeme ve ürün başına miktar girer. Ürün varsayılanına dönüş mümkündür.
Planlamaya gönderimde sipariş özel satırları varsa onlar, yoksa ürün satırları
kopyalanır. Sonraki reçete değişikliği plan ihtiyaçlarını değiştirmez.
Planlamaya gönderilmiş sipariş reçetesi düzenlenemez.

**Doğrulama ve yayın.** Ön yedek ~/erp-snapshots/orderrecipe18. SQLite
üzerinde 91 test geçti; PostgreSQL kilit testlerinden 6 tanesi SQLite'da
atlandı. Docker PostgreSQL'de 91/91 test geçti. Tarayıcı kabul akışı geçti.
Migration 0016 uygulandı. Canlı sipariş ekranında varsayılan reçete, özel
reçete kontrolü ve yeni sipariş formu açıldı. HTTP 200. Üç mevcut sipariş
korundu. Canlı siparişe özel reçete kaydı yazılmadı. Geçici dağıtım cron
görevi kaldırıldı.

# ERP proje hafızası ve devam notu

Son güncelleme: 18 Aralık 2026 (Europe/Istanbul).

## 18 Aralık — ret düzeltmesi, yeniden üretim sayacı ve son yayın

Ürün reddi ve sevkiyat düzeltmesi üzerinde çalışılırken önceki denemelerde
iki hata bulundu. Reddetme fonksiyonunda aynı miktar iki defa artırılıyordu.
İş emri onay bekleyen miktarı da kalan üretim miktarı üzerinden hesaplayıp
eşzamanlı onayda bir bildirimi erken reddedebiliyordu. Düzeltildi. Reddedilen
miktar vardiyada bir kez tutulur, onaylı ve net üretilmiş sayaç azaltılır.
İş emri hedefi net üretilen miktardan hesaplanır. Kalite bekleyen miktar
net üretim eksi onaydan hesaplanır.

**Doğrulama.** Yerel SQLite 65 test geçti, altı PostgreSQL kilit testi atlandı.
Docker PostgreSQL üzerinde 71/71 test geçti. Eşzamanlı onay testi sabit bir
kazanan miktar varsaymıyor, üretilen toplamın aşılmadığını ve tek hareket
kaldığını doğruluyor. Firefox kabul senaryosu 20 stok + 40 kabul + 4 yenileme,
planlama, vardiya, tüketim, kalite ve sevk adımlarını geçti. Red formu tam
sipariş tamamlandıktan sonra görünmediği için önceki tarayıcı testi düzeltildi;
bu tarayıcı akışına red adımı dahil edilmedi. Red/yeniden üretim akışının
ayrı Django testleri geçiyor. Canlı ön yedek ~/erp-snapshots/reject18.
0014–0015 uygulandı, PostgreSQL healthy, web Up, HTTP 200. Canlı sipariş sayısı
3, açık numaralı iş emri 0. Test kayıtları ayrı DB'de kaldı. Cron dağıtım
görevleri kaldırıldı.

**Sınır ve devam.** Otomatik browser akışı red formunu tamamlanmadan önce
kullanmadı; red ve yeniden üretim Django testleriyle doğrulandı. Tamamlanmış
emirde red formu sunulmuyor. Gerçek üretim malzemesi reddedilen ürünün yeniden
işlenmesine yetmeyebilir. Rework öncesinde yeni malzeme tahsisi ve onaylı
düzeltme yöntemi tasarlanmalı. Canlı siparişte denenmedi.

## 18 Aralık — vardiya, lot tüketimi, kalite, sevkiyat ve kapasite

**Kapsam.** Kullanıcı planlanan çalışmalara devam edilmesini istedi.
Orijinal PDF'ler üst klasörde yok. Önceki analizdeki 5444 örneği, vardiya
(s.2, 5, 10–17), tüketim ve kapasite (s.22–28) ile üretim akışı kullanıldı.
Aşağıdaki yöntemler uygulama tercihidir, firma onayı sayılmamalı.

**Yapıldı.** 0012 Shift, MaterialUse, ShiftEvent, MaterialAllocation.consumed
ve üç ayrı firma yetkisi. Sistem yöneticisi dışındaki mevcut üyelerin yeni
yetkileri varsayılan kapalı. Numaralı emirden vardiya tarihi, adı, personel,
dakika ve miktar girilir. Malzemeler plan ihtiyacına orantılı, kümülatif
üç basamaklı hesap ve rezervasyon sırasıyla tüketilir. Ek fire serbest
lottan gerekçeyle düşer. Hata halinde vardiya ve tüm stok değişiklikleri
geri alınır. İhtiyaç eksiği hesabında tüketilen miktar yeniden açılmaz.
Stok uzlaştırma kalan rezervasyonu gösterir. Ürün onayı ve sevk ayrı belge
satırı ve kullanıcıyla vardiya düzeyinde kısmi yapılabilir.
0013 CapacitySlot ile firma yöneticisi emir başına tek isteğe bağlı aralık
ayırır. Aynı iş merkezi adı veya atanmış kalıbın çakışması engellenir.
İlk üretimden önce gerekçeyle zaman iptali yapılabilir. Vardiya raporunda
üretim tarihleri, iş merkezi, çalışan, ürün, sipariş ve vardiya filtreleri,
kişisel sütunlar, CSV ve malzeme bazlı net tüketim / fire bulunuyor.

**Doğrulama.** ~/erp-snapshots/shifts18 ve calendar18 altında dağıtım öncesi
kaynak, PostgreSQL ve medya arşivleri var. Yeni yedekler listelendi, tam geri
yükleme denenmedi. Docker PostgreSQL son test 66/66. SQLite 61 geçti, beş
eşzamanlılık testi atlandı. Aynı vardiyanın eşzamanlı gönderilmesi tek kayıt,
çakışan iki zaman isteği tek rezervasyon üretti. Ek kg malzemesi sentetik
test verisidir. İzole Firefox kabul testinde 5444 için 20 stok + 40 kabul
+ 4 yerine teslim, iş emri iptal / yeniden açma, takvim, 3+5 üretim,
64 sac tüketimi, kalite, 8 sevk ve rapor doğrulandı. FIRMA_KILAVUZU.md,
YOL_HARITASI.md ve qa/README.md güncellendi.

**Canlı durum.** Compose ile 0012 ve 0013 uygulandı. Web ayakta, PostgreSQL
sağlıklı. İki firma ve üç sipariş korundu. Test hareketleri ayrı veritabanında.
Canlı Firefox 1350 ve 500 px genişlikte iş emirleri, takvim, rapor, sütunlar
ve stok uzlaştırma sayfalarını açtı. Fiziksel telefon veya yük testi yapılmadı.
Kullanıcı Docker grup üyeliği geçici cron işleriyle kullanıldı. İşler kaldırıldı.

**Açıklar ve önerilen devam.** İlk somut adım kısmi ürün reddinin ve yeniden
işlemenin modelini tasarlayıp 8 üründen 2'si reddedildiğinde en fazla 6
ürünün sevk edilebildiği testi yazmak. Ardından gerekçeli ters kayıt, ürün
lotu ve palet sevk bilgileri. Şu anda onaysızlar bekler, ürün reddi ve
düzeltme yok. Personel ve merkez metindir. Takvimde otomatik kapasite
optimizasyonu ve mola takvimi yok. Çok kalemli satış, finans, maliyet ve
genel yönetim raporları henüz tamamlanmadı. Eski demo akışı ayrı duruyor.

## 18 Aralık — numaralı iş emri ve son doğrulama

**Kaynak ve kapsam.** Üst klasörde PDF yok. Buradaki üretim akışı, istek
s.2, 8, 27, 28 ve 5444 örneği esas alındı. Kullanıcı genel ERP geliştirmesine
devam edilmesini istedi. İşletmeye özgü onay ve rota kuralları açık.

**Uygulandı.** 0011 WorkOrder. Hazırlıkta en az bir ihtiyaç, tam rezervasyon,
lot ve malzeme eşleşmesi, tanımlı kalıpların hazır olması kontrol ediliyor.
Firma yöneticisi planlama, stok ve iş emirleri açıkken iş merkezi, sorumlu ve
bitiş giriyor. Hedef sipariş adedi. Sipariş başına tek açık emir, plan ve
rezervasyon kilidi, üretim öncesi gerekçeli iptal, tekrar açılışta yeni numara.
Planlanan operasyonlar kapatılabilir. Numaralı liste ve detay, eski sipariş
bazlı listeden ayrı. İş emri açmak üretim başlatmıyor. Operasyonlar için
uyarı gösterimi, kalıp yoksa geçiş, tek açık emir ve yönetici yetkisi ilk
uygulama tercihleri. Kişisel sütunlar eski sipariş bazlı tabloda, yeni
numaralı tablo sabit. Görevlerin tamamı canlı sistemde otomatik uygulanmıyor.

**Doğrulama.** Yeni yedek ~/erp-snapshots/jobs18 altında. Docker Compose
ile 0011 uygulandı. Firefox izole PostgreSQL testinde 5444 akışından sonra
numaralı iş emri açıldı, plan kilidi ve gerekçeli iptal doğrulandı. İlk
51 test sonrasında uygulama dağıtıldı. Eklenen üç testle son PostgreSQL
sonucu 54/54. Eşzamanlı iki açılışta tek iş emri oluştu. SQLite 51 geçti,
3 eşzamanlılık testi atlandı. Migration ve git diff kontrolleri temiz.
PostgreSQL sağlıklı, web çalışıyor. Canlı Firefox üzerinden sipariş, iş
emirleri, planlama, satın alma ve stok uzlaştırma açıldı. Canlıda üç sipariş,
sıfır numaralı emir var. Testler geçici veritabanındaydı. Cron işleri kaldırıldı.

**Önerilen devam.** Önce vardiya gerçekleşmesi için ayrı veri modeli, tarih,
personel, süre, üretim adedi ve tekilleştirme anahtarı ekle. Ardından ayırma
satırından lot bazlı tüketim ve fire hareketlerini ayrı tut. 5444 iki vardiya
testinde 8 ürün ve 64 sac, ek malzemeli testte kg/adet ayrımı, fazla tüketim
ve yinelenen bildirimin reddi, kısmi üretim sonrası iptal kilidi kontrol edilsin.
Stok uzlaştırmada tüketileni ayrılan bakiyeden düşmeden gerçek üretimi
açma. Ürün kalite, kısmi sevk, kapasite, finans onayı ve yük testleri hâlâ açık.

## 18 Aralık — satın alma, stok kontrolü ve izole tarayıcı testi

**Kapsam.** Kullanıcı geliştirme ve testlere onay beklemeden devam edilmesini
istedi. Üst klasörde PDF bulunmadı. Bu dosyadaki satın alma, mal kabul, stok
ve 5444 analizleri kullanıldı. Önerilen iş kuralları işletme kabulü değildir.

**Yapıldı.** Satın almada firma ve kullanıcıya göre sütun seçimi, sipariş,
malzeme, tedarikçi, ihtiyaç tarihi ve durum filtreleri, gecikme, teslim
bekleyen, kontrolde, kabul, ret bakiyeleri, sayfalama ve filtreli CSV.
Mal kabul satırına bağlantı ve ayrı dış hizmet listesi. Gecikme hesabı
ihtiyaç tarihi geçmiş, teslim bekleyen talepleri kapsar.
Stokta eski ve yeni lotların ayrı bakiyeleri, aynı kodlar için uyarı ve
rezervasyon geçmişi. Birleştirme veya veri taşıma yapılmadı. 0010 ile
ReservationRelease eklendi. Firma yöneticisi üretim öncesi, satın almaya
bağlanmamış stok ayırmasını tek işlemde, gerekçe kaydıyla geri alabilir.
Bu yönetici yetkisi yeni uygulama tercihidir. Açılışta seed_demo kaldırıldı.
Önceden yüklenmiş firmalar ve siparişler aynen duruyor.

**Kontrol.** Canlıda yedek öncesi ve sonrası 2 firma ve 3 sipariş var.
~/erp-snapshots/procure18 altında kaynak, veritabanı ve medya yedeği.
PostgreSQL arşivi ayrı bir geçici veritabanına geri yüklendi, kayıt sayıları
kontrol edildi. Medya arşiv listesi doğrulandı, tam medya kurtarma denenmedi.
Docker Compose ile kuruldu, 0010 uygulandı, DB healthy, web Up, giriş 200.
Doğrudan soket erişimi olmayan kabukta kullanıcının Docker grup üyeliği
geçici cron işleriyle kullanıldı. Bu görevler kaldırıldı.
SQLite 46 geçti, 2 kilit testi atlandı. PostgreSQL 48/48 geçti. Bunların
ikisi eşzamanlı teslim/kalite ve aynı rezervasyonu iki kez geri alma.
Firefox canlıda 1350 ve 500 pikselde liste, filtre ve sütun kontrolü.
İlk tarayıcı betiği filtreyi tedarikçi giriş alanıyla karıştırdı. Seçici
düzeltildikten sonra temiz PostgreSQL test veritabanında otomatik kabul
testi geçti. 5444 için 20 stok + 40 kabul + 4 yerine teslim = 64, eksik 0,
3 rezervasyon. qa/run_browser.sh yeniden çalıştırıldı, PASS ve QA OK.
Geçici test veritabanı kaldırıldı ve 18963 kapandı. Canlıya test kaydı yazılmadı.

**Önerilen sonraki somut adım.** Planlama ihtiyaçlarının tam ayrılması,
kalıp ve operasyon durumunu gösteren hazırlık kontrolü yaz. Ayrı iş emri
kaydı ve tekrar açmayı önleyen kilit testiyle başla. Üretim başladığında
geri almayı engelle ve eski tek malzemeli üretim geçişini ayrı tut.
Depo hareket defteri, kısmi rezervasyon geri alma, teklif/finans onayı,
işlem yetkileri, üretim ve sevk akışı, fiziksel cihaz ve yük testleri açık.
Bu doğrulamalar tüm ERP'nin üretime hazır olduğunu göstermez.

## 18 Aralık — sipariş alanları ve kişisel sütunlar

**İstek ve kaynak.** Kullanıcı, firmaların sipariş bilgilerini ve sütunları
kendilerinin ayarlayabilmesini istedi. PDF asılları yok. Mevcut analizdeki
5444 örneği, teknik bilgiler ve s.28 liste gereksinimleri kullanıldı.

**Uygulandı.** 0009 ile Order.custom_values, ScreenRevision ve PersonalView.
Firma yöneticisi satış ekranında başlıkları, sırayı, giriş, zorunluluk ve
varsayılan listeyi ayarlar. Altı tür özel alan, arşivleme, son 10 sürümden
geri dönüş, modül kontrolü, sipariş formu, detay ve planlama doğrulaması
eklendi. Sipariş tablosunda arama, teslim aralığı, durum, sıralama, sayfalama
ve filtreli CSV var. Sipariş, planlama stoğu ve iş emri kişisel sütun
tercihleri firma, ekran ve kullanıcı bazında saklanıyor. FIRMA_KILAVUZU.md
güncellendi. Firma içeriklerine özel yeni zorunlu alan dayatılmadı.

**Doğrulama.** Ön yedek ~/erp-snapshots/fields18/ altında. Docker Compose
ile güncellendi, PostgreSQL üzerinde 41/41 test geçti. 0009 uygulandı,
iki sipariş korundu. Firefox ile Tailscale adresinden giriş, iki firma,
sipariş listesi ve detay, alan türü seçimi, kişisel sıralama, stok ve iş
emri sütun sayfaları doğrulandı. Yazma senaryoları test veritabanındaydı.
Canlı tercihler değiştirilmedi. Dar pencere kontrolü fiziksel telefon testi
yerine geçmez. Tam yedek geri yükleme tatbikatı yapılmadı.

**Sınırlar ve önerilen devam.** Gizleme yetkilendirme sağlamaz. Özel alan
tanımlama yalnız siparişlerde, özel seçenekler ve tür ekleme sonrası sabit.
İş emri listesi mevcut siparişlerden türetiliyor. Eski demo stoğu ayrı.
Sonraki öneri satın alma talep listesini ortak kişisel sütun altyapısına
bağlamak, tedarikçi ve teslim filtrelerini, kapalı modül ve firma ayrımı
testlerini eklemek. Stok uzlaştırması ve çok kalemli sipariş hâlâ açık.

## 18 Aralık — genel ERP, firma profilleri ve mal kabul

**Güncel talimat.** Kullanıcı orijinal PDF'ler olmadan mevcut analizlerle
geliştirmeye başlanmasını, Özdekan gereksinimlerinin o firmaya uygulanmasını,
ERP'nin genel amaçlı ve modüllerin firma bazlı seçilebilir olmasını istedi.
Orijinal PDF'ler bu bilgisayarda bulunamadı. Buradaki süreç analizi, özellikle
s.8 ve 28, satın alma ve üretim eşleştirmeleri kullanıldı.

**Uygulandı.** Django oturum açma, üyelik ve firma kapsamı, modül yönetimi
ve giriş kalite yetkileri, sistem yöneticisi için yeni firma ve kullanıcı
yönetimi. Başlangıç şablonları ticaret, üretim, kalıplı üretim. Firma ekranı,
doğrudan URL ve bağlı POST işlemleri kontrol ediliyor. Modül kapanınca veriler
saklanıyor. Değişiklikler sürüm ve kullanıcıyla kaydediliyor. Eski manufacturing
bayrağı eski tek malzemeli akışın stok/sevk hesabı için korundu. Yeni modüller
ayrıca seçiliyor. Özdekan 9 seçenek, Örnek Ticaret 4 seçenek ile başladı.

Özdekan demo 5444 için yeni reçetede adet başına 8 sac tanımlandı. 160 adetlik
eski lot yeni stoğa kopyalanmadı. Gerçek sipariş planlamaya gönderilmedi.
Yeni mal kabul ekranında kısmi teslim, bekleyen kontrol, kısmi veya tam ret,
yerine teslim ve kabul edilen miktarın otomatik rezervasyonu var. Bu, belgede
açık kalan kalite ve ayırma kuralı için ilk uygulama tercihi. İşletme onayı
alınmış sayılmamalı. Her teslim satırı ayrı lot kaydı oluşturur. Kabul edilen
miktarın tamamı siparişe ayrıldığından serbest bakiye sıfır olur.

**Ortam.** Docker Compose ile 0004–0008 uygulandı. Gunicorn ve WhiteNoise
kullanılıyor. DEBUG kapalı. Mevcut Tailscale 8000 adresi korundu. Yerel .env
Git ve Docker build dışında. Değişiklik öncesi PostgreSQL ve media yedekleri
~/erp-snapshots/modules18/ altında. Arşiv listeleri kontrol edildi, tam geri
yükleme denenmedi. Docker grubunu gören geçici kullanıcı cron görevleri
kullanıldı. İlk yönetici hesabı oluşturuldu. Parolaları depoya yazmayın.

**Docker testleri.** PostgreSQL geçici test_erp üzerinde toplam 36 test geçti.
İki ayrı kullanıcının aynı anda teslim ve ardından kalite kararı göndermesi
tek teslim kaydı, tek 64 adet rezervasyon ve sıfır açık ihtiyaçla sonuçlandı.
Canlı kod sonrasında yalnız test ve belge eklendi. Cron görevleri kaldırıldı.

**Kontrol.** SQLite 35 test başarılı, PostgreSQL kilit testi SQLite'da atlandı.
Firefox ile canlı giriş, iki firma, modül seçimleri ve çıkış doğrulandı.
390 piksel görünümde yeni firma, modül, sipariş, üyelik ve teslim sayfaları
yatay taşmadan açıldı. Kalıcı sipariş sayısı 2. Canlı veriye test teslimi
yazılmadı. Yeni ekranların kayıt senaryoları geçici test veritabanında çalıştı.

**Kalanlar.** Üyeler açık modüllerde standart yazma yetkisine sahip. İşlem
bazlı roller, giriş denemesi sınırı, TLS, demo verilerinin temiz kurulumdan
ayrılması, düzeltme ve iade, finans onayı ve yeni planlamanın iş emri,
kalite ve sevke bağlanması eksik. Üretime hazır tam ERP değildir.

**Önerilen devam.** FIRMA_KILAVUZU.md ve YOL_HARITASI.md'ye bak. İlk adım
Lot ve MaterialLot bakiyelerinin uzlaştırma raporunu salt okunur üretmek,
ardından depo hareket defteri ve rezervasyon geri alma testleri. Sonraki
aşama çok malzemeli iş emri. Bu sıralama kullanıcı onayı bekleyen öneridir.
Aşağıdaki eski durum değerlendirmeleri kendi tarihleri için geçerlidir.

## 16 Aralık 2026 — Yerel yapay zekâ cevap kesintisi

Önceki 4096 bağlamın dolduğu ve 1024 çıkış tavanına ulaşıldığı doğrulandı.
Ollama ve Open WebUI 12288 bağlama geçirildi. Özel profiller ve sohbet
ayarlarında num_predict=-1, WebUI özetleme eşiği 5600, yeni belgelerde tam
metin eşiği 4000 karakter. Analiz profilinin çakışan selamlama talimatı
kaldırıldı. 4073 giriş tokenı ile kesilen cevap tekrar testinde Ollama,
WebUI ve yerel Tailscale adresinde 194 tokenla sonuna ulaştı. Üç model
24 maddelik yanıtı bitirdi. WebSocket özetleme ve sentetik PDF doğrulandı.
Ayrıntılar masaüstündeki Yanit-Kesintisi-16-Aralik.md içinde. Takas doldu,
OOM görülmedi. İçerik hataları devam edebilir. Sonraki kontrol uzak cihazda
önceden kesilmiş konuşmadan yeni istem denemesi. ERP koduna ve verilerine
dokunulmadı, ERP ve Portainer HTTP 200. ERP testleri ve iş akışı PDF'leri
bu altyapı çalışmasında yeniden ele alınmadı.

## 15 Aralık 2026 — Open WebUI kısa mesaj düzeltmesi

Oturum kimlikli Merhaba isteğinde HTTP 400 yeniden üretildi. WebUI'de
otomatik yerleşik araçlar kapatıldı, belge aktarımı için legacy seçildi.
Sekiz sohbet seçeneği 4096 bağlam ve 1024 yanıt sınırıyla HTTP 200 ve
tam akış verdi. PDF ve embedding doğrulandı. Masaüstü raporu güncellendi.
ERP koduna dokunulmadı, ERP testleri ve süreç PDF incelemesi yapılmadı.
Sonraki kontrol açık tarayıcı sekmesini yenileyip yeni sohbette denemek.

## 15 Aralık 2026 — Ubuntu üzerinde ayrı yerel yapay zekâ sunucusu

Kullanıcının altyapı talebiyle ERP deposu dışında Ollama, üç Qwen sohbet/kod
modeli, Qwen3 Embedding, Open WebUI, Continue ve Tailscale üzerinden anahtarlı
API kuruldu. Ayrıntılar yerel masaüstündeki Yerel-Yapay-Zeka-Raporu.md içinde.
ERP/MES koduna bağlantı veya veri aktarımı yapılmadı. İleride entegrasyon
istenirse ilk adım, hedef konteynerden /api/models erişimini salt okunur
doğrulamak ve sunucu tarafı anahtar yönetimini belirlemek. Model testlerinde
çizelgeleme hataları görüldü. Otomatik iş kararı verilmemeli.

Ubuntu kopyasında önceden değişmiş compose.yaml ve core/settings.py korundu.
ERP web burada Tailscale IPv4 üzerinde 8000 portunda, eski localhost kaydı
bu makineyi yansıtmıyor. Mevcut ERP web ve PostgreSQL konteynerleri aynı
kimliklerle çalışmaya devam etti, DB healthy, ERP yönlendirme sonrası ve
Portainer HTTP 200. ERP testleri çalıştırılmadı, süreç PDF'leri altyapı
çalışmasında tekrar okunmadı. Yapay zekâ tarafında 27 performans ölçümü,
örnek iki dilli PDF sorgusu ve API kontrolleri yapıldı. Uzak cihaz, gerçek
yeniden başlatma ve VS Code içi etkileşim kontrolü bekliyor.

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
## 22 Aralık — Windows paketi

24 Aralık firma oluştur görünümü: kullanıcının 127.0.0.1:8005/firmalar/yeni/
ekran görüntüsünde form çok dar bir sütuna sıkışmıştı. Nedeni `base.html` içinde
firma seçili değilken sidebar render edilmemesine rağmen `.app-frame` grid'inin
238 px sidebar sütununu ayırmasıydı; ana içerik bu ilk sütuna düşüyordu.
Firma yokken `no-sidebar` sınıfı ve tek sütun düzeni eklendi. Firma oluştur
formu geniş/dar ekran için ayrı iki sütunlu kart düzenine geçirildi; alanlar,
hatalar ve şablon açıklaması açık biçimde gösteriliyor. Üst çubuk dar ekranda
satır kırabiliyor. Başlangıçta düşünülen manifest static değişikliği testte
collectstatic öncesi hata verdiği için kaldırıldı; paket yalnız doğrulanan
düzen düzeltmelerini içeriyor.

Doğrulama: tüm SQLite testlerinde 108 geçti, PostgreSQL'e özel 6 atlandı;
`manage.py check`, diff ve ZIP bütünlüğü temiz. Ekran görüntüsündeki HTML/CSS
sebebi kodda giderildi; Windows üzerinde yeni sürümün görsel kontrolü henüz
yapılmadı. Sonraki adım Windows otomatik güncellemesi veya yeni ZIP sonrası
firma oluştur sayfasını yenileyip genişliğini ve firma kayıt akışını doğrulamak.

23 Aralık Windows geri bildirimi: kullanıcı eski görünümde `Firma ekle`
bağlantısının tıklanmadığını bildirdi. Windows tarayıcı URL'si, ekran görüntüsü,
çalışan konteyner sürümü ve hata çıktısı henüz gelmedi; kök neden doğrulanmadı.
Kodda firma oluşturma rotası ve POST akışı mevcut; testte çalışıyor. Superuser
için `Firma ekle` bağlantısı sol menüden yüksek z-index'li üst çubuğa taşındı;
firma yokken ana içerikte de `Firma oluştur` bağlantısı eklendi. ZIP yenilendi.
Üç hedefli test, `manage.py check`, ZIP bütünlük ve diff kontrolleri geçti.
Windows gerçek ortamında tıklama ve kayıt henüz doğrulanmadı. Kullanıcıya
`http://127.0.0.1:8005/firmalar/yeni/` doğrudan adresi verildi. Sonraki adım
Windows'taki tam URL ile doğrudan rotanın sonucunu alıp eski sunucu/önbellek,
yetki veya arayüz nedenini ayırmak; ardından gerekirse gerçek nedenini düzeltmek.

23 Aralık kurulum dosyası sadeleştirmesi: kökteki `BASLAT.cmd` ile aynı işi
yapan `windows/BASLAT.cmd` kaldırıldı. `DURDUR.cmd` durdurma ve güncelleme
işaretini tek başına yürütüyor; `windows/DURDUR.ps1` kaldırıldı. Güncelleme
izleme döngüsü `windows/GUNCELLE.ps1 -Watch` içine taşındı ve ayrı
`GUNCELLE-IZLE.ps1` kaldırıldı. Pakette iki CMD, iki PowerShell betiği kaldı.
ZIP 120 dosyayla yeniden oluşturuldu; ZIP bütünlüğü, Compose yapılandırması,
`manage.py check` ve diff kontrolü temiz. Windows çalıştırma testi yapılmadı.
Sonraki adım güncel ZIP'i Windows'a aktarıp kök BASLAT/DURDUR ve otomatik
güncellemeyi gerçek Docker Desktop ortamında doğrulamak.

23 Aralık paket düzeni: ZIP açılınca `erp-windows/BASLAT.cmd` doğrudan görünür;
kökte `DURDUR.cmd` de var. Başlatma betiği kurulu Docker Desktop kapalıysa
kendi açıp hazır olmasını bekler. HTTP hazır olunca boş kurulumda doğrudan
ilk kurulum sayfasını, mevcut kullanıcı varsa giriş sayfasını tarayıcıda açar.
Otomatik güncelleyici kökteki CMD dosyalarını da sonraki sürümlerde yeniler.
ZIP yeniden üretildi: 123 dosya, bütünlük kontrolü temiz. Compose config,
`manage.py check` ve diff kontrolü temiz. Windows üzerinde gerçek çift
tıklama yapılmadı. İlk kullanıcı adı/parola ve firma adı kullanıcı tarafından
arayüzde girilmeli; Docker yapılandırması için işlem gerekmez. Sonraki adım
paketi Windows'ta çıkarıp kök `BASLAT.cmd` ile ilk kurulumu doğrulamak.

Windows otomatik güncelleme isteği için başlatma sonrası çalışan arka plan
denetçisi eklendi. GitHub `main` commit'i beş dakikada bir kontrol ediliyor;
yeni commit varsa kaynak ZIP indirilip doğrulanıyor, PostgreSQL custom yedeği
`update-backups/` altına alınıyor, kaynak dosyaları güncellenip Compose build
ile servis yenileniyor. HTTP 200 kontrolünden sonra sürüm kaydediliyor.
Başarısızlıkta eski kaynaklar geri kopyalanıp Compose tekrar başlatılıyor;
veritabanı migration'ı otomatik geri alınmıyor. `.env`, DB ve medya volume'leri
korunuyor. Durdurma betiği denetçiyi de sonlandıracak işaret bırakıyor.
Güncelleme geçmişi/hataları `guncelleme.log` dosyasında. Windows paketine
`.dockerignore` de eklendi; `.env` ve güncelleme yedekleri build dışında.

Doğrulama: ZIP bütünlüğü, Compose yapılandırması ve diff kontrolü geçti.
PowerShell veya Windows ortamı bu Mac'te bulunmadığından otomatik güncelleme
uçtan uca çalıştırılmadı. Yeni koddan sonra uygulama testleri yeniden
çalıştırılmadı (önceki 107 test sonucu uygulama koduna aittir). Sonraki adım
Windows'ta yeni paketi açıp başlangıcı, GitHub'da yeni commit sonrası otomatik
yenilemeyi, HTTP yanıtını ve `guncelleme.log` kaydını doğrulamak.

Git gönderimi için uzak `main` üzerindeki yalnız ZIP içeren `ae9e96e` commit'i
yerel dala fast-forward ile alındı. Güncel ZIP, kurulum kaynakları ve ilk
kurulum arayüzü Git gönderimi için hazırlandı. Çıkarılmış `erp-windows/`
klasörü aynı ZIP'in yerel kopyası olduğundan Git dışında tutuldu.

İlk kullanım geri bildirimi üzerine boş veritabanında giriş ekranından açılan
`/ilk-kurulum/` formu eklendi. Form yönetici kullanıcı adı/parolası ve ilk
firmayı birlikte oluşturur, kullanıcıyı otomatik giriş yaptırıp firma modül
ayarlarına yönlendirir. İlk kullanıcı oluştuktan sonra kurulum rotası kapanır.
Yönetici için mevcut `Firma ekle` bağlantısı ve firma oluşturma akışı korunur.
Windows başlatma betiği servis hazır olunca tarayıcıyı açar. Kurulum yönergesi
arayüz akışına göre güncellendi ve ZIP yeniden oluşturuldu.

Doğrulama: ilk kurulum ve sonraki firma oluşturma testleri geçti. Tüm SQLite
test paketinde 107 test geçti, PostgreSQL'e özel 6 test atlandı. ZIP bütünlüğü
ve Compose yapılandırması temiz. Windows'ta gerçek açılış denenmedi; mevcut
Windows kurulumunun verileri ve kullanıcı tipi görülmedi. Önceden kullanıcı
oluşturulmuş bir veritabanında ilk kurulum ekranı açılmaz; mevcut yöneticiyle
giriş yapıp `Firma ekle` kullanılmalı. Sonraki adım güncel ZIP'i Windows'ta
kurup ilk kurulum, giriş ve yeni firma oluşturmayı tarayıcıda doğrulamak.

Kullanıcının isteğiyle Compose dış portu 8000'den 8005'e değiştirildi;
konteyner iç portu 8000 kaldı. Windows başlatma betiğinin HTTP kontrolü ve
kurulum adresi 127.0.0.1:8005 oldu. ZIP yeniden üretildi; ZIP bütünlüğü ve
Compose yapılandırması doğrulandı. Windows üzerinde canlı başlatma yapılmadı.

Kullanıcının çift tıklayarak başlatma beklentisi üzerine `windows/BASLAT.cmd`
eklendi ve ZIP yeniden oluşturuldu. CMD, PowerShell betiğini çağırır ve hata
çıktısını görebilmek için pencereyi açık tutar. ZIP bütünlüğü yeniden doğrulandı;
Windows üzerinde gerçek çift tıklama testi hâlâ yapılmadı.

Kullanıcının Windows'ta çalıştırılabilir paket isteği için `erp-windows.zip`
hazırlandı. Paket Django kaynak kodunu, Dockerfile/Compose yapılandırmasını,
PowerShell başlatma-durdurma betiklerini ve `WINDOWS_KURULUM.md` yönergesini
içeriyor. Başlatma betiği Docker Desktop durumunu kontrol eder, ilk kullanımda
`.env` içinde rastgele gizli anahtar oluşturur, `docker compose up --build -d`
çalıştırır, servis durumunu gösterir ve giriş sayfasında HTTP 200 bekler.
Mac `.env`, veritabanı, medya ve yedekleri pakete alınmadı. Windows'ta ilk
kurulum boş veritabanıyla başlar; yönetici hesabı ayrıca oluşturulur.

Doğrulama: ZIP bütünlük kontrolü temiz, `docker compose config --quiet`
başarılı, `manage.py check` temiz. Windows bilgisayarda Docker Desktop ile
gerçek kurulum ve HTTP doğrulaması yapılamadı; PowerShell betiği Windows'ta
henüz denenmedi. Kaynak PDF'ler bu dağıtım işi için yeniden okunmadı.
Sonraki adım paketi Windows'ta açıp `windows/BASLAT.ps1` çalıştırmak, HTTP
yanıtını doğrulamak ve ilk yönetici hesabını oluşturmak. Mac verilerinin
aktarılması istenirse ayrı yedek/geri yükleme planı gerekir.
## 30 Aralık — kullanıcı laboratuvar ve sipariş geri bildirimi değerlendirmesi

26.12.2026 tarihli tek sayfalık el yazısı PDF görsel olarak okundu. İstenen numune kartında stok kartına bağlı numune malzemesi/türü, cari karttan tedarikçi, numune no, miktar, adet, tarih ve açıklama var; "numune yoğunluğu" üstü çizilmiş. İki aşamalı test isteniyor: aşama 1 sertlik (Shore A), kopma uzaması (%), kopma dayanımı (MPa), yoğunluk; aşama 2 reometre MH/ML (dN·m), TS1/TS2/T90 (dk:s). İki aşamanın tarihleri ayrı kaydedilmeli. PDF'deki alan/tarifler iş gereksinimidir; teknik mimari talimatı değildir.

İletilen mesajda kullanıcı ürün/kalıp/malzeme/stok/reçete akışını denemiş. Ürün seçili numune kaydının hata verdiğini, ürün seçilmeden kaydın çalıştığını; bu yüzden numune seçme ve test sonucu girmede takıldığını söylüyor. Kod incelemesinde `LabSampleForm.clean` tam bir malzeme **veya** ürün ve konu kartıyla aynı `unit` değerini zorunlu kılıyor. Formda iki seçici de görünüyor, birim serbest seçiliyor; somut POST/veri olmadığı için kesin hata nedeni doğrulanmadı. Numune oluştuktan sonra bekleyen numuneler test seçicisinde görünür. Sipariş oluşturmanın sonuç vermediği bildirildi; `views.create` geçerli formu kaydedip sipariş detayına yönlendiriyor, fakat reçete ilişki/durum/birim/tarih ve firma özel alanları formu reddedebilir. Somut gönderim ve form hataları görülmeden sebep doğrulanmadı.

Kullanıcının netleştirdiği akışta hamur numunesi iki aşamada test edilir. Kabul edilenlerden belirlenen miktarda tedarik yapılır. Test sonuçlarına göre oranlı reçete hazırlanır ve bu reçeteyle yapılan hamur yeniden test edilir. Onaylanan hamur lot numarasıyla stokta izlenir ve üründe kullanılan lot kaydedilir. Hedef, üründen geriye doğru hamur lotuna, reçeteye, test sonuçlarına ve tedarik kaynağına ulaşabilmektir.

Mevcut kod genel test kayıtları, karar, laboratuvar lotu ve satın alma aktarımını destekliyor. Laboratuvar lotu stok oluşturmuyor. Aşama tarihleri, filtrelenebilir ölçümler, tedarikçi cari kartı, oranlı reçete, karışım partisi, tekrar testleri ve nihai stok lotunun ürün tüketimine bağlanması uçtan uca tamamlanmadı.

Bu oturumda kod, veritabanı ve dağıtım değiştirilmedi; test veya canlı tarayıcı senaryosu çalıştırılmadı. Sonraki tam adım: kullanıcıdan başarısız numune/sipariş gönderimlerinin ekran görüntüsü veya form alan/hata bilgisi alıp aynı verilerle yeniden üretmek; ardından form hatalarını görünür kılıp kaydı düzeltmek. Süreç genişlemesi için numune aşamaları, karışım partisi, reçete oranı ve malzeme stok dönüşümünün iş kuralları ayrı tasarlanmalı. Bu öneriler henüz onaylı uygulama kararı değildir.

## 30 Aralık — numune, hamur LOT ve sipariş geliştirmesi

26 Aralık taraması, laboratuvar, satın alma ve satış akışları incelendi. Numune formunda tek seçim ve otomatik birim, tedarikçi kartı, adet, iki tarihli dokuz ölçüm, aşama kararı ve arama eklendi. Genel test yolu korunuyor. Siparişte ürün, birim ve termine uygun reçeteler filtreleniyor, hata özeti ve başarı mesajı var. Müşterinin sipariş hatası kendi verileriyle doğrulanmadı.

Mevcut kabul ve satın alma aktarımından sonra yeni teslimlerin stok lotu kaydediliyor. Yürürlükteki kg karışım formülü için her bileşenden bir serbest lot seçiliyor. Girilen baz miktar ve fireye göre tüketim yapılır. Tekrar testinin iki aşaması uygun olup yetkili onaylayınca HAM kodlu stok açılır. Ürün reçetesinde bu malzeme kullanılarak mevcut rezervasyon ve tüketim yoluyla izlenebilir. Oranları kullanıcı belirliyor. Ret halinde tüketim geri alınmıyor. Bunlar ilk uygulama tercihleri. Eski teslim lotları geriye dönük eşlenmedi.

0026 ve 0027 hazır. SQLite testlerinde 104 geçti, 6 PostgreSQL testi atlandı. Docker soketine erişilemedi. Dağıtım, Windows paketi güncellemesi ve tarayıcı testi yapılmadı. Sonraki adım Docker erişimiyle PostgreSQL testlerini ve tarayıcıda numune, tedarik, karışım, sipariş ve tüketim akışını doğrulamak.

## 30 Aralık — GitHub güncellemesi

Laboratuvar, sipariş ve 0026–0027 migration değişiklikleri main dalına gönderim için hazırlandı. Gönderim öncesi yerel ve uzak taban 7f6990a. Windows izleyicisi doğrudan main arşivini indiriyor. Ayrı kurulum ZIP'i yenilenmedi. Sonraki kontrol Windows guncelleme.log kaydında yeni sürümü ve numune kayıt ekranını doğrulamak. Bu aşamada müşteri bilgisayarında kurulum doğrulanmadı.

## 30 Aralık — Mac güncellemesi tamamlandı

a8325d2 Docker Compose ile kuruldu. backups/mac-lab-update-20261230/ altında PostgreSQL ve medya arşivleri alındı, listeleri doğrulandı. Tam geri yükleme denenmedi. 0026 ve 0027 uygulandı. PostgreSQL sağlıklı, web 127.0.0.1:8005 üzerinde çalışıyor. Giriş HTTP 200, yönetici test istemcisinde /firma/1/laboratuvar/ HTTP 200 ve yeni kauçuk alanı mevcut. Önce ve sonra 2 firma, 6 sipariş, 0 numune. PostgreSQL test veritabanında 110/110 geçti. Sonraki kontrol tarayıcıda iki aşamalı numune ve sipariş kaydı. Windows kurulumu bu doğrulamanın dışında.

## 30 Aralık — fiziksel testlerin görünürlüğü

Firma 1'de numune yoktu. Test başlıkları ve ölçümler ilk ekrana alındı. Kauçuk kaydı sonrası fiziksel test, ilk aşama sonrası reometre formu otomatik açılır. SQLite laboratuvar testleri 9/9 geçti. Mac Compose yenilendi, DB sağlıklı, giriş ve yönetici test istemcisinde laboratuvar 200, fiziksel test başlığı doğrulandı. Tarayıcıda otomatik kaydırma denenmedi. Sonraki kontrol yeni numunede formun açılması. Bu düzenleme GitHub'a gönderilmedi.

## 30 Aralık — Laboratuvar akışı kontrolü ve yerel düzeltmeler

Numuneler ve testler, yeni numune, lot ve tedarik, hamur hazırlama ayrı sekmelerde. Test formu seçilen numuneye bağlı. İlk ölçümden önce normal numune kartı düzeltilebilir. Sonrasında ölçüm izi korunur. Tarih sırası, dokuz ölçümün tamlığı, uygunsuzlukta onay engeli, stok satırı kilidi ve satın alma modülü izni kontrol edildi. İlk aşama uygunsuzsa ek reometre ölçümü yapılabilir, onay verilemez. Bu ek ölçüm bir uygulama tercihidir.

Mac Compose güncellendi. Dört sekme yönetici test istemcisinde 200. NUM-000001 mevcut ürün numunesi, fiziksel aşama uygunsuz olduğundan düzeltme kapalı, reometre açık, onay gizli. Canlı numune değiştirilmedi. PostgreSQL testleri 112/112 geçti. DB sağlıklı, giriş 200. Tarayıcıda görsel test ve Windows dağıtımı yapılmadı. Sonraki kontrol tarayıcıda yeni malzeme numunesi, iki test, lot, tedarik ve kg formülüyle tekrar test. Kullanıcı GitHub main dalına gönderilmesini istedi. Windows otomatik güncellemesi sonrasında guncelleme.log ve dört sekme kontrol edilmeli.

### 30.12.2026 — Safari görsel kontrolü
Yerel ürün, sipariş, planlama, stok, iş emirleri ve numune ekranları incelendi. Sevkiyat ve 390 px form görünümleri izole Django test verisiyle statik önizlemede kontrol edildi. Test senaryosu geçti. Canlı veri ve kod değişmedi. Bulgular ERP_TEST_RAPORU_2026-12-30.md içinde. Önerilen sonraki adım fiziksel test geçmişini üstten erişilebilir yapmak ve dar ekranda modül kaydırmasını belirginleştirmek. Gerçek telefon ve Windows doğrulaması açık.

### 30.12.2026 — Görsel düzeltmeler
Ölçüm geçmişi reometreden önce, mobil menüde kaydırma ipucu, koyu marka ve takvim destekli tarayıcılarda gg.aa.yyyy giriş eklendi. Compose yeniden kuruldu, web ve db çalışıyor, kök 302, 120 test geçti. Safari'de fiziksel başlık ve 31.12.2026 aktarımı görüldü. Sonraki kontrol Safari takvim açılır penceresinden gün seçimi ve telefonda menü. GitHub'a gönderilmedi.
