# Laboratuvar modülü taslak gereksinimi

20 Aralık 2026 · Numune/test/lot dilimi ve iki satın alma aktarım yolu
uygulandı (migration 0024–0025; canlıya dağıtılmadı).

## Kullanıcı isteğinde belirtilenler

- Firma bazında açılıp kapanabilen ayrı bir Laboratuvar modülü olacak.
- Numune giriş kayıtları tutulacak.
- Numuneye ait test sonuçları kaydedilecek.
- Numune test sonucuna göre onaylanacak veya reddedilecek.
- Onaylanan numuneler Satın Alma'ya gönderilebilecek.
- Numune, lot numarası ve test sonucu arasında izlenebilir ilişki olacak.
- Kullanıcı açıklaması: oransal lot hesabı yapılmayacak; seçili kabul edilmiş
  numuneler birleştirilince tek lot numarası üretilecek.
- Kullanıcı kararı: onaylı numune hem mevcut sipariş satın alma talebine
  kalite bağı olarak bağlanabilsin hem de bağımsız satın alma talebi açabilsin.

## Uygulanan ilk kayıt modeli

- `LabSample`: firma, numune numarası, numune türü/kaynağı, malzeme veya ürün,
  tedarikçi, tedarikçi lotu, alınma zamanı, miktar/birim, açıklama, oluşturan,
  karar ve durum.
- `LabTestResult`: numune, test adı/yöntemi, ölçülen değer, birim, alt/üst
  limit veya metinsel kabul ölçütü, geçti/kaldı sonucu, testi yapan ve zamanı.
- `LabSampleLot`: bir veya daha fazla onaylı numuneyi bağlar, miktarları toplar
  ve `LAB-{firma}-{sıra}` kodu oluşturur. Aynı malzeme/ürün ve birim gerekir;
  farklı tedarikçi/kaynak lotlar birleştirilebilir ve kaynak izleri numunelerde
  kalır. Bu işlem stok bakiyesi oluşturmaz.
- Laboratuvar lotu, aynı malzeme için eşleşen mevcut sipariş `PurchaseRequest`
  kaydına kalite bağı (`lab_lot`) olarak eklenebilir veya miktar ve ihtiyaç
  tarihi girilerek bağımsız `PurchaseRequest` yaratabilir. Her laboratuvar lotu
  yalnız bir kez aktarılır. Bağımsız kayıt Satın Alma listesine, tedarikçi
  sipariş adımına ve mal kabul/giriş kalite akışına girer.
- Karar: bekliyor/onaylandı/reddedildi; kararı veren kullanıcı,
  zaman ve gerekçe. Zorunlu testler tamamlanmadan onay verilememeli.
- Onaylı numune Satın Alma'ya bir kayıt bağlantısıyla aktarılır; kaynak numune,
  laboratuvar lotu, malzeme ve karar izi korunur.

Bu ilk dilimde ölçüm kabul ölçütü metin alanıdır. Otomatik alt/üst tolerans
değerlendirmesi, zorunlu test planı/revizyonu ve ölçüm düzeltme geçmişi henüz
yoktur.

## Mevcut kodla entegrasyon

`PurchaseRequest.requirement` artık mevcut siparişe bağlı talep için isteğe
bağlıdır; `company`, `material` ve `lab_lot` kaynak alanlarıyla ortak satın alma,
teslim ve kabul akışı kullanılır. Eski kayıtlar migration 0025 ile
`MaterialRequirement` üzerinden firma/malzeme değerlerini alır. Kabul edilen
bağımsız satın alma teslimi serbest stok lotuna girer; sipariş bağlı teslim
ilgili gereksinime ayrılmaya devam eder.

## Yetki ve günlük

`laboratory` firma modülü ve kullanıcı modül izinlerine eklendi. Roller:

- laboratuvar teknisyeni: numune açma ve test sonucu girme;
- laboratuvar onaylayıcısı: testleri kontrol edip onay/ret verme;
- satın alma onaylayıcısı: talep edilen satırı tedarikçiye sipariş etme.

Numune oluşturma, test ekleme/düzeltme, onay/ret ve satın almaya aktarım mevcut
`AuditEvent` günlüğüne hedef numune/lot ve aktörle yazılmalı. Onay/ret ve test
sonucu geçmişi uygulama ekranından silinmemeli.

## Kabul testleri

- Firma ve kullanıcı modülü kapalıysa laboratuvar ekran/API işlemleri erişilemez.
- Numune ve malzeme/lot firma sınırı dışına taşamaz.
- Zorunlu test eksiği veya başarısız test varken onay mümkün olmaz.
- Ret için gerekçe ve kullanıcı/zaman kaydı zorunludur.
- Onaylı numune yalnız bir defa Satın Alma'ya aktarılır; tekrar aktarım idempotent
  olur ve kaynak numuneye bağlı kalır.
- Satın alma kaydı numune, lot, test özeti ve onaylayan kullanıcıyı gösterir.
- Reddedilen numuneden satın alma talebi açılamaz.
- Her geçiş audit log'a aktör, işlem, hedef ve zamanla yazılır.

## Açık iş kuralı

Lot anlamı ve iki satın alma aktarım yolu kararlaştırıldı. Numunenin hangi
aşamada alındığı (tedarik öncesi tedarikçi numunesi, mal kabul lot numunesi
veya üretim numunesi) ileride daha ayrıntılı türlerle modellenebilir.

## Bu dilimin doğrulaması

`manage.py check`, migration drift kontrolü ve laboratuvar testleri (7/7)
geçti. Testler yetki/modül kapısı, test yokken/başarısızken onay engeli, ret
gerekçesi, lot toplamı, farklı kaynak izleri, mevcut sipariş talebine bağlantı,
bağımsız talep, tek sefer aktarım ve bağımsız talebin satın alma/mal kabul
akışını kapsıyor. Tüm test paketi 106 geçti; PostgreSQL'e özel 6 eşzamanlılık
testi SQLite nedeniyle atlandı. `check`, migration drift ve diff kontrolü temiz.
Bağımsız satın alma talebinin kabul edilen teslimi serbest stok lotuna girer;
siparişe bağlı talebin kabulü mevcut davranışta olduğu gibi rezervasyona
ayrılır.

Migration 0024–0025 Compose PostgreSQL'e uygulandı. Dağıtım öncesi yedek
`/home/halil/erp-snapshots/laboratory25-20261220/` altında; PostgreSQL dökümü
`pg_restore -l`, medya arşivi `tar -tzf` ile okundu. Canlı PostgreSQL testleri
106/106 geçti. Son durumda PostgreSQL healthy, web servisi Up, giriş HTTP 200;
firma/sipariş/ürün/satın alma sayımları 2/3/3/2 olarak korundu. Testlerden
sonra canlı test veritabanı temizlendi; numune veya teslim kaydı eklenmedi.
Adres `http://100.118.175.105:8000/` olup Compose portu Tailscale arayüzüne
bağlıdır. Görsel tarayıcı kabul turu ayrıca yapılmadı.
