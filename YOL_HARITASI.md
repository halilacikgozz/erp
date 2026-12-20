# Genel amaçlı ERP geliştirme planı

20 Aralık 2026 · Öncelik, aynı uygulamanın farklı firmalara ayarlanabilmesi.
Bu belge uygulanan adımları ve önerilen geliştirme sırasını ayırır.

## Uygulanan temel

- [x] Ürün kimlik kartı ile bağımsız, sürümlü reçete kartını ayırma; ürün–reçete
  varsayılan/alternatif bağı kurma ve sipariş reçetesini açık seçme
- [x] Ürün ve reçete ekranlarını ayrı, bağımsız etkinleştirilebilir firma modülleri yapma
- [x] Eski ürün/sipariş reçetelerini koruyarak yeni reçete kayıtlarına geçiş
- [x] Firma bazında sipariş alanları, sürüm geçmişi, filtreli CSV çıktısı
- [x] Sipariş, planlama stoğu ve iş emri için kişisel sütun seçimi ve sıralama
- [x] Satın alma sütunları, teslim ve kontrol bakiyeleri, gecikme ve CSV
- [x] Stok uzlaştırma raporu, rezervasyon geçmişi ve kontrollü geri alma
- [x] Demo yüklemesini başlangıçtan ayırma, izole Firefox kabul testi
- [x] Plan hazırlık kontrolü, numaralı iş emri açma, plan kilidi ve gerekçeli iptal
- [x] Vardiya üretimi, lot tüketimi, ek fire, kısmi ürün onayı ve sevkiyat
- [x] Üç işlem yetkisi ve kişisel sütunlu vardiya raporu
- [x] İş merkezi ve kalıp için isteğe bağlı tek zaman aralığı, çakışma kontrolü

- [x] Firma üyeliği, modül yönetimi ve giriş kalite yetkisi
- [x] Firma kullanıcısı başına modül grant'i ve yönetici yetki ekranı
- [x] İş yazma istekleri/ek dosya indirmeleri için kullanıcı ve hedef kayıt günlüğü
- [x] Stok, mal kabul ve satın alma siparişi için ayrı işlem rolleri
- [x] Ticaret, üretim ve kalıplı üretim için başlangıç şablonları
- [x] Laboratuvar numunesi, test sonucu, kabul/ret, kullanıcı rolleri ve
  kabul edilmiş numunelerden izlenebilir birleşik laboratuvar lotu (migration
  0024; canlı dağıtım bekliyor)
- [x] Firma bazlı ekran, form ve işlem kontrolü, değişiklik kaydı
- [x] Reçeteden ihtiyaç, kısmi rezervasyon ve eksik miktar talebi
- [x] Satın alma talebinden teslim, kontrol, ret ve kabulü siparişe ayırma

## Önerilen sonraki iş paketleri

1. **Üretim sarfı ve yeniden işleme.** Ürün reddi net üretimi düşürüyor ama
   önceki sarfı düzeltmiyor. Brüt üretim, hurda, yeniden işleme, ek sarf ve net
   kabul hareketlerini ayrı kaydet. Her lot ve vardiya sarfının muhasebesi
   yeniden üretim boyunca tutmalı. Gerçek iş kuralı belirlenmeden kodlama.
2. **Stok defteri, roller ve izlenebilirlik.** Eski demo stoğu ile planlama lotları için
   geçiş/uzlaştırma; ardından depo/konum, hareket defteri, lot tekilliği, bloke,
   iade ve sayım. Her depoda giriş-çıkış ve serbest/ayrılmış/bloke bakiyesi
   defterle eşleşmeli. Depo, satın alma, mal kabul ve planlama yazma yetkileri
   ayrıca belirlenmeli. Eski stokları karşılaştırmasız birleştirme.
3. **Ürün ve reçete yaşam döngüsü.** Ürün düzenleme/pasife alma, ürün teknik
   revizyonu, reçeteyi kopyalayıp yeni taslak sürüm, taslak bileşen düzenleme
   ve ürün-reçete bağı/default tarihçesi. Ürün, reçete ve sipariş snapshot'ları
   birbirinden bağımsız sürümlenmeli.
4. **Sipariş ve ticaret.** Cari/adres, teklif, fiyat/para birimi, çok kalem,
   onay, kontrollü revizyon, iptal ve kısmi kapama. Sipariş anındaki ürün,
   reçete ve teknik spesifikasyon değişmez snapshot olmalı.
5. **Laboratuvar canlı doğrulaması.** Numune/test, karar, birleşik lot ve
   mevcut talebe bağlama ya da bağımsız satın alma talebi açma geliştirildi.
   Bağımsız talep mevcut sipariş/teslim/kabul ekranlarına bağlandı. Migration
   0024–0025 canlıya çıktı; PostgreSQL üzerinde 106/106 test ve HTTP 200
   doğrulandı. Görsel tarayıcı kontrolü yapılmadı. Ayrıntı `LABORATUVAR_MODULU.md`.
6. **Kalite ve sevkiyat.** Girdi/ara/son kontrol karakteristiği ve toleransı,
   kusur/disposition, karantina, DÖF, sevkiyat başlığı/satırı, palet/etiket,
   taşıyıcı, teslim kanıtı ve iade hareketi.
7. **Satın alma, rota ve MES.** Tedarikçi kartı, teklif kıyaslama, fiyat,
   finans onayı; çok seviyeli reçete, birim dönüşümü, operasyon rotası,
   kapasite/duruş ve OEE.
8. **Ürünleştirme.** Kurulum otomasyonu, eğitim, güncelleme, kurtarma
   tatbikatları, gözlemleme, güvenlik incelemesi ve yük testleri.

Her aşamada firma sınırı, kapalı modül, hata halinde geri alma ve gerçek
PostgreSQL eşzamanlılık testlerini koru. Üretim öncesinde genel üyelikten
daha ince işlem yetkileri, oturum güvenliği, yedekten dönüş ve gerçek işletme
kabulü tamamlanmalı. Analizlerden çıkan örnekleri çekirdek iş kurallarına
sabit firma adı, ürün veya miktar olarak ekleme.

- [x] Siparişin ürün varsayılan reçetesinden ayrılabilmesi, firma içi malzeme
  doğrulaması ve planlamaya aktarımda reçete anlık görüntüsü

Ürün teknik revizyonu (`ProductRevision`), çok kalemli sipariş (`OrderLine`),
reçete revizyonunu çoğaltıp yeni taslak yapma ekranı ve operasyon rotası
bağımsız sonraki işlerdir. İlk ürün/reçete ayrımının kapsamına dahil değildir.
