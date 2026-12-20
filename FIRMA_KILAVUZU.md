# ERP · Firma ve modül yönetimi

## İlk kurulum

Bu makinedeki mevcut kurulumda yönetici hesabı oluşturuldu. Yeni bir kurulumda
.env dosyasında rastgele ve kalıcı bir ERP_SECRET_KEY belirleyin. Örneğin
`openssl rand -hex 48` ile yalnız kendi bilgisayarınızda üretebilirsiniz.
Compose port bağlamasını ve core/settings.py içindeki ALLOWED_HOSTS listesini
kurduğunuz bilgisayara uyarlayın. .env ve kullanıcı parolalarını Git'e eklemeyin.

```bash
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py test
```

Compose başlatıldığında örnek veri eklenmez. Yönetici yeni firmayı
ekrandan oluşturur. Yalnız ayrı demo ortamında örnekler istenirse
`docker compose exec web python manage.py seed_demo` çalıştırılabilir.
Mevcut örnekler korunur. Üretim kullanımı öncesinde veritabanı erişim
bilgileri, TLS, giriş denemesi sınırları ve erişim politikaları gözden geçirilmelidir.

## Bir firmayı açma

1. Sistem yöneticisiyle oturum açıp **＋ Firma** seçin. Firma adını ve ticaret,
   üretim veya kalıplı üretim şablonunu seçin. Yeni firma boş başlar.
2. **Firma modülleri** ekranında ilgili modülleri işaretleyip kaydedin.
   Kapatılan modüllerin verisi kalır. Doğrudan ekran adresi ve işlem istekleri
   de kapatılır. Yeniden açmak için aynı ekrandan kutuyu işaretleyin.
3. **Kullanıcılar** altında kullanıcı ekleyin. Normal kullanıcıya personel
   veya süper kullanıcı yetkisi vermeyin. **Firma üyelikleri** altında her
   kullanıcı ve firma çifti için ayrı kayıt ekleyin.
4. Üye, o firmanın açık ekranlarını ve standart işlemlerini kullanabilir.
   Modül yönetimi, giriş kalite, vardiya, ürün kalite ve sevkiyat ayrı yetkilerdir. Süper kullanıcı
   tüm firmalara erişir. Modül anahtarları kullanıcı bazlı görünürlük sağlamaz.
   Örneğin satış kapalıyken planlamada sipariş referansı görülebilir.

## Özdekan örneği

5444 numaralı demo siparişinde 8 adet elastomer mesnet var. Mevcut analizde
ürün başına 8 sac yer aldığı için örnek reçete 64 adet ihtiyaç oluşturur.
Gerçek siparişi değiştirmeden önce ayrı bir deneme ortamında çalışın.

- Ürün ve reçete ekranı malzeme ve ürün kartlarını tutar. Lot girişi için
  stok, kalıp kartı için kalıphane de açık olmalı.
- Satışta teknik alanları ve ekleri kaydedip üretim planlamaya gönderin.
  Planlama aktarımı reçeteyi siparişe kopyalar ve teknik düzenlemeyi kilitler.
- Stoktan ayırma, kalıp seçimi ve satın alma talebi ilgili modüle bağlıdır.
  Eski demo lotları ile planlama lotları ayrıdır. Aynı miktarı iki kez girmeyin.
- Satın almada tedarikçiyi kaydedin. Mal kabul işlemleri stok ve satın alma
  açıkken yapılabilir. Teslim belgesi ve satır numarasını birlikte girin.
  Her teslim satırının referansı aynı satın alma kaydında benzersiz olmalıdır.
- Önerilen ilk kalite kuralında teslim bekletilir. Kontrol yetkilisi kabulü
  yazar. Tam ret için 0 girilir. Eksik kabulde ret gerekçesi gerekir. Kabul
  edilen miktar o siparişe ayrıldığından yeni lotun serbest stoğu sıfırdır.
  Ret miktarı yeni bir belge satırıyla tekrar teslim alınabilir.
- Bu aşamada kontrol kararı kesindir. Düzeltme, iade, finans onayı, bağımsız
  depo girişi ve çok malzemeli üretimden sevke geçiş henüz uygulanmadı.

## Sipariş alanları ve kişisel listeler

1. İlgili firmayı seçin. Siparişler → Alanları yönet bağlantısı firma yöneticilerine açıktır.
2. Yeni alan eklerken adını ve veri türünü seçin. Metin, tam sayı, ondalık sayı,
   tarih, evet/hayır ve seçim listesi desteklenir. Seçim listesinde her satıra
   farklı bir değer yazın. Tür ve seçenekler ekleme sonrası sabittir.
   Firma başına arşivdekiler dahil 60 özel sipariş alanı tanımlanabilir.
3. Firma düzeninde başlığı düzenleyin. Oklar alan sırasını değiştirir. Form,
   giriş ve düzenleme ekranlarını belirler. Zorunlu işareti yeni siparişte,
   detay kaydında ve planlamaya geçişte kontrol edilir. Liste sütunu
   varsayılan görünümü belirler. Değişiklikleri kaydedin.
4. Sipariş no, müşteri, ürün, adet ve teslim tarihi girişte zorunludur.
   Listede bunlardan en az birini varsayılan bırakın. Üretim ve sevk
   sayıları hesaplanır. Kapalı modüllerin alanları gösterilmez.
5. Özel alanı arşivlemek için form ve listeyi kapatın. Yeniden açıldığında
   önceki değerler görünür. Son 10 sürümden geri yükleyebilir veya ilk
   ayarlara dönebilirsiniz. Bu işlem sipariş verilerini geri sarmaz.
6. Siparişler, Stok ve İş emirleri → Sütunlarım ile her kullanıcı kendi
   sırasını ve sütunlarını seçebilir. Firma düzenine dön düğmesi yalnızca o
   ekrandaki kişisel tercihi siler. Stok tercihi planlama stoklarına aittir.
   Sütun gizleme yetki kısıtlaması sağlamaz.
7. Siparişlerde başlığa tıklayarak sıralayın. İlk hücre siparişi açar.
   CSV indir, filtreye uyan tüm sayfaları seçili sütun sırasıyla aktarır.

Özdekan için örnek görünümde sipariş no, müşteri, ürün, ebat, adet, teslim
tarihi, üretilen, onaylanan, sevk edilen ve sevk bekleyen birlikte izlenebilir.
Bu örnek çalışanların mevcut tercihlerini değiştirmez.

## Satın alma ve teslim bakiyesi

Satın alma → Sütunlarım ekranında malzeme kodu, birim, tedarikçi, ihtiyaç
tarihi, durum, talep, kabul, ret, kontrol ve teslim bekleyen miktarları seçin.
Filtreler ve CSV malzeme taleplerine uygulanır. Dış operasyon listesi ayrı
sayfalanır. İhtiyaç tarihi geçmiş ve teslim bekleyen satırlar gecikmiş görünür.

Teslim bekleyen miktar, talepten kabul edilen ve kontroldeki miktarlar düşülerek
hesaplanır. Örneğin 44 sac teslim edilip 40 kabul edilirse kalan 4 yeniden
teslim alınabilir. Ret sütunu önceki retlerin toplamını korur. Teslimler
bağlantısı doğrudan ilgili mal kabul kaydına götürür.

## Rezervasyonu düzeltme

Firma yöneticisi, planlama ekranında **Bu rezervasyonu geri al** bölümünden
gerekçe girerek tek bir ayırma işleminin tamamını geri alabilir. İhtiyaca
satın alma talebi açılmışsa veya üretim başlamışsa bu işlem kapalıdır.
Kısmi düzeltmede önce rezervasyonu geri alıp sonra doğru miktarı ayırın.
İşlem tarihi, kullanıcı ve gerekçe Stok → Rezervasyon geçmişi ekranındadır.

Stok → Stok uzlaştırma iki stok yapısını ayrı ayrı gösterir. Lot kodu
eşleşmesi otomatik birleştirme gerekçesi değildir. Aynı kodlu satırları
teslim belgeleri ve fiziksel sayımla karşılaştırın. Eski stokta birim
tanımlı olmadığı için listeler arasında toplam hesaplanmaz.

## Numaralı iş emirleri

1. Üretim planlama, stok ve iş emirleri modüllerini açın. Sipariş planında
   gerekli malzemeleri ayırın. Tanımlanmış kalıp taleplerinin hazır olması
   gerekir. Uygulama kalıp gerekip gerekmediğini ürün adından çıkarmaz.
2. Firma yöneticisi, İş emri hazırlığı bölümünde iş merkezini, sorumluyu ve
   planlanan bitiş tarihini girer. Hedef sipariş miktarıdır. Açık operasyonlar
   uyarı olarak gösterilir ve iş emri açıldıktan sonra tamamlanabilir.
3. İş emirleri → Numaralı iş emirleri üzerinden emri inceleyin. Bir siparişte
   bir açık emir bulunabilir. Plan ve stok ayırma değişiklikleri kilitlenir.
   İş emri açılışı üretim, tüketim veya vardiya bildirimi oluşturmaz.
4. Üretim başlamadan önce firma yöneticisi emir detayında gerekçe girerek
   iptal edebilir. Rezervasyonlar korunur. Plan düzenlenip yeni numarayla
   iş emri açılabilir. İptal edilen emrin kaydı saklanır.

## Kapasite takvimi

İş emirleri → Numaralı iş emirleri → ilgili emir → Planlanan çalışma.
Firma yöneticisi üretim başlamadan önce Türkiye saatiyle tek bir başlangıç
ve bitiş aralığı ayırabilir. Planlama modülü gerekir. Zaman ayırmak isteğe
bağlıdır. Zaman kaydını gerekçeyle iptal etmek iş emrini iptal etmez.

Aynı iş merkezi veya aynı fiziksel kalıp için çakışan zamanlar engellenir.
İş merkezi adının yazımını standartlaştırın. Aynı makineyi iki farklı adla
kaydetmek çakışmanın görülmemesine neden olabilir. Kalıp kontrolü plan
üzerinde seçilen kalıp kartlarıyla yapılır. Teslim tarihleri, vardiyalar ve
mola sürelerine göre otomatik çizelgeleme yapılmaz.

## Üretim, ürün kontrolü ve sevk

Sistem yöneticisi Kullanıcılar → Firma üyelikleri üzerinden gereken izinleri
ayrı ayrı seçer. Üç yeni izin mevcut üyelerde başlangıçta kapalıdır.

| İzin | Gerekli modüller | Kullanım |
| --- | --- | --- |
| Vardiya bildirebilir | İş emirleri, stok | Üretim ve fire |
| Ürün kalitesini onaylayabilir | İş emirleri | Vardiya ürünlerine kısmi veya tam onay |
| Sevkiyat kaydedebilir | İş emirleri, stok, satış | Onaylanan miktarı kısmen veya tamamen sevk |

1. İş emrinde tarih, vardiya, personel, çalışma dakikası ve üretilen adet
   girin. Vardiya ve personel serbest metindir. Üretimden sonra emir kilitlenir.
2. Sistem her ihtiyacı üretilen adede oranlar ve rezervasyon sırasıyla
   tüketir. Kümülatif hesap üç ondalık basamakta yapılır. Son vardiyada
   reçete ihtiyacının tamamı tüketilmiş olur. Fiilen farklı lot kullanacaksanız
   üretime başlamadan önce planı düzeltin.
3. Ek fire varsa malzemenin serbest stok lotunu, miktarı ve gerekçeyi girin.
   Fire reçeteye dahil değildir. Serbest stok yetersizse vardiya kaydedilmez.
4. Vardiya satırında kontrol adedi ve belge satırı ile ürün onayı verin.
   Onaylanmayan ürünler beklemede kalır. Aynı satırdaki sevk formunda
   belge satırı ve adedi girin. Her vardiyada her işlem türü için ayrı
   belge satırı kullanın. Bu kayıt resmi sevk belgesi üretmez.
5. İş emirleri → Vardiya raporu üzerinden üretim tarihine, personele,
   siparişe, ürüne, iş merkezine ve vardiyaya göre filtreleyin. Sütunlarım
   seçimini CSV çıktısı da kullanır. Malzeme toplamları birimlerine göre
   ayrı gösterilir. Onay ve sevk değerleri bu vardiyaların güncel bakiyesidir.

Ürün kalite yetkilisi, onaylanmış vardiya miktarını gerekçeyle reddedebilir;
bu miktar sipariş hedefinde yeniden üretime açılır. Ancak reddedilen ürünün
malzeme tüketimi stok hareketinden geri alınmaz ve yenileme üretiminin standart
reçete sarfı doğru biçimde ayrıca yazılmaz. Bu nedenle ret/yeniden üretim
sayacı vardır, fakat malzeme ve maliyet uzlaştırması tamamlanmış değildir.
Canlı işletme öncesi bu senaryoyu gerçek stokta kullanmayın; önce deneme
verisinde doğrulayın. Sevk edilmiş ürünün kalite reddi de mevcut akışta yoktur.

## Ürün ve bağımsız reçeteler

Ürün kartı ve reçete kartı ayrı kayıtlardır. Ürün kataloğunda SKU, ad, grup,
satış birimi ve açıklamayı girin. Reçete malzemelerini ürün kartına yazmayın.

1. **Bağımsız reçete oluştur** bölümünde firma içi kod, ad, tür, revizyon,
   baz çıktı miktarı/birimi ve açıklama ile taslak reçete açın. Henüz ürüne
   bağlamadan saklayabilirsiniz.
2. **Reçeteye bileşen ekle** bölümünde reçeteyi ve aynı firmaya ait malzemeyi
   seçin; baz çıktı başına miktarı, planlama fire yüzdesini ve notu girin.
3. Reçete tamamlanınca kataloğunda **Yürürlüğe al** seçin. Yürürlükteki
   reçetenin bileşenleri değiştirilemez; değişiklik için aynı reçete kodunda
   sonraki revizyon numarasıyla yeni taslak oluşturun.
4. **Ürün–reçete ilişkisi** ile uyumlu ürün ve yürürlükteki reçeteyi bağlayın.
   Ürün başına bir varsayılan reçete olabilir; başka bağlı reçeteler alternatif
   olarak kalır. Geçerlilik tarihlerini gerektiğinde doldurun.
5. Yeni siparişte bağlı reçete açıkça seçilir. Varsayılan önerilir; seçilen
   reçete sipariş termininde geçerli ve o ürünle ilişkili olmalıdır.
6. Firma yöneticisi sipariş ekranında **Bu siparişe özel reçete tanımla**
   bölümünden malzemeleri değiştirirse sipariş koduna bağlı bağımsız yeni
   reçete revizyonu yaratılır. **Ürün varsayılan reçetesini kullan** seçeneği
   ürün bağındaki varsayılana döndürür.

Planlamaya gönderimde seçilmiş reçete baz çıktısına ve fire yüzdesine göre
malzeme ihtiyaçlarına çevrilir; bu ihtiyaçlar sipariş için sabit kalır.
Malzemenin birimi malzeme kartından gelir. Mevcut üç ondalık basamak
korunur. Katalog revizyonu ve ürün teknik revizyonu ayrı yönetilir; ürün
teknik revizyon ekranı henüz tamamlanmadı. Eski ürün reçetesi satırları
geriye uyum için tabloda tutuluyor, yeni reçete düzeninde kullanılmamalı.
