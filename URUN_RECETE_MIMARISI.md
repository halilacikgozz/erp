# Ürün ve reçete veri modeli

18 Aralık 2026 · Kullanıcı kararı: ürün ve reçete ayrı ana kayıtlar olacak;
aralarında ilişki bulunacak ama biri diğerinin içinde eritilmeyecek.

## Ana ayrım

- **Ürün**, satılan/üretilen kimliği tanımlar: firma içi kod (SKU), ad, ürün
  grubu, satış birimi, durum ve teknik ürün revizyonları. Ölçü, yoğunluk,
  ağırlık, müşteri teknik dokümanı ve ürün çizimleri ürün spesifikasyonuna
  aittir. Reçete malzemeleri ürün alanları değildir.
- **Reçete**, kendi kodu, adı, türü, revizyonu ve yaşam döngüsü olan bağımsız
  üretim tanımıdır. Ürün reçeteye bağlanabilir; bir ürünün alternatif
  reçeteleri, bir reçetenin de uyumlu birden çok ürünü olabilir. Reçeteyi
  katalogda üründen bağımsız açmak ve yönetmek mümkündür.
- **Ürün–reçete bağı**, varsayılan/alternatif rolü, geçerlilik tarihleri ve
  ürün varyantı/koşulunu taşır. Bağ, reçetenin kimliği veya sahibi değildir.
- **Sipariş satırı**, ürün, miktar ve seçilmiş ürün teknik revizyonuyla
  birlikte kullanılacak reçeteyi açıkça seçer. Ürün için varsayılan reçete
  bulunuyorsa formda önerilir; kullanıcı görmeden sessizce uygulanmaz.
- **Siparişe özel değişiklik**, katalog reçetesini değiştirmez. Seçilen
  reçetenin sipariş için ayrı bir revizyon/kopyası oluşturulur ve planlamaya
  aktarımda satırları anlık görüntü olarak sabitlenir. Böylece sipariş geçmişi
  katalogdaki sonraki değişikliklerden etkilenmez.
- **Rota/operasyon**, reçeteden ayrı tutulur. Reçete malzeme bileşimini,
  rota hangi iş merkezinde hangi işlemlerin yapılacağını tanımlar. İş emri
  ikisini de seçip revizyonlarını sabitleyebilir.

## İlişki şeması

```mermaid
erDiagram
    PRODUCT ||--o{ PRODUCT_REVISION : has
    PRODUCT ||--o{ PRODUCT_RECIPE : compatible_with
    RECIPE ||--o{ PRODUCT_RECIPE : assigned_to
    RECIPE ||--o{ RECIPE_REVISION : has
    RECIPE_REVISION ||--o{ RECIPE_LINE : contains
    MATERIAL ||--o{ RECIPE_LINE : component
    SALES_ORDER ||--o{ ORDER_LINE : contains
    PRODUCT ||--o{ ORDER_LINE : ordered_as
    PRODUCT_REVISION ||--o{ ORDER_LINE : specification
    RECIPE_REVISION ||--o{ ORDER_LINE : selected_recipe
    ORDER_LINE ||--o{ ORDER_RECIPE_SNAPSHOT : freezes
    ORDER_RECIPE_SNAPSHOT ||--o{ ORDER_RECIPE_LINE : contains
    WORK_ORDER }o--|| ORDER_LINE : fulfills
    ROUTE_REVISION ||--o{ ROUTE_OPERATION : sequences
    ORDER_LINE }o--o| ROUTE_REVISION : may_select
```

## Ekran davranışı

1. **Ürün kataloğu:** ürün kartı, ürün grubu, SKU, satış birimi, teknik
   revizyonlar ve çizimler. Ürün kartında reçete satırları düzenlenmez.
2. **Reçete kataloğu:** firma içinde bağımsız reçete oluşturma; kod, ad, tür,
   revizyon, çıktı baz miktarı/birimi, geçerlilik ve durum. Alt satırlarda
   malzeme/yarı mamul, miktar, birim, fire/tolerans, alternatif ve not.
3. **Ürün–reçete ilişkileri:** ürün kartında uygun reçeteleri ilişkilendir,
   varsayılan/alternatif seç ve geçerlilik koşulu tanımla.
4. **Sipariş:** her sipariş satırında ürün ve miktar; ürün teknik revizyonu
   ve reçete açıkça görünür. Ürün veya siparişe özel uyarlama, katalogdaki
   reçeteyi sessizce değiştirmez.
5. **İş emri:** ürün teknik revizyonu, reçete revizyonu ve varsa rota
   revizyonunun sabit kopyasına bağlanır. Katalog güncellemesi açılmış işi
   geriye dönük değiştirmez.

## Aşamalı veri geçişi

### İlk dilim uygulandı (18 Aralık 2026)

`Product` kartında SKU, ürün grubu, satış birimi, açıklama ve aktiflik alanları
var. Bağımsız `Recipe` satırı kod/tür/revizyon/durum/baz çıktı ve geçerlilik
bilgilerini tutuyor. `RecipeComponent` malzeme miktarı, yüzde fire ve notu;
`ProductRecipe` varsayılan/alternatif ürün bağını tutuyor. Siparişte seçili
reçete kaydediliyor. Siparişe özel reçete kaydı her seferinde bağımsız
`Recipe` revizyonu oluşturuyor; eski `OrderRecipeLine` yalnız geçiş uyumluluğu
için yeni özel reçeteyle eşzamanlı yazılıyor. Planlama seçili reçete
bileşenlerinden ihtiyaç snapshot'ı oluşturuyor. Ürüne bağlı olmayan taslak
reçeteler katalogda oluşturulabilir, bileşenleri eklenebilir ve sonradan
yürürlüğe alınabilir. Yürürlükteki bileşenler değiştirilemiyor.

0017–0018 canlıya uygulandı. Eski satırlar ve miktarlar korunarak yeni
kayıtlara kopyalandı; eski tablolar kaldırılmadı. Yedekten geçici PostgreSQL
kopyası üzerinde migration ve 96 test geçti; canlıda servis/HTTP ve tarayıcı
ekranları doğrulandı. Detaylar `PROJE_DURUMU.md` günlüğünde.

İlk dilimde şu hedefler henüz yok: ayrı `ProductRevision` teknik spesifikasyon
kayıtları (ebat/tip/hacim hâlâ sipariş alanı), çok ürünlü `OrderLine`, rota
revizyonları, reçeteyi kopyalayıp yeni taslak revizyon açma kolaylığı ve eski
reçete tablolarının kaldırılması. Mevcut `Recipe.version` her revizyonu ayrı
Recipe satırı olarak temsil eder; bağımsız `RecipeRevision` tablosu henüz
oluşturulmadı.

Mevcut sistemde `Product` temel ürün kartıdır, `RecipeLine` ürünün altında
malzeme satırları tutar ve `OrderRecipeLine` sipariş özel satırlarını tutar.
Bunlar hemen silinmeyecek.

1. Yeni bağımsız `Recipe`, sürümlü reçete satırları ve ürün–reçete bağı
   eklenir. Eski her ürün reçetesi aynı firma ve malzeme kimliklerini koruyarak
   varsayılan bağımsız reçeteye kopyalanır.
2. Eski sipariş özel satırları siparişe özel reçete anlık görüntüsüne çevrilir;
   aktarım öncesi/sonrası satır ve miktar sayıları uzlaştırılır.
3. Yeni sipariş ekranı önceki ürünü ve reçete davranışını gösterecek şekilde
   çalışır. Yeni kayıtlarda ürün ve reçete ayrı seçilir; planlama mevcut
   `MaterialRequirement` snapshot'ını korur.
4. Eski iş emirleri ve raporlar yeni bağlantılarla okunabildiği doğrulanınca
   eski satır tabloları yalnız ayrı bir sonraki göçte kaldırılır. Canlı
   siparişlerin reçetesi kendiliğinden değiştirilmez.

## İlk dilim dışında tutulacaklar

Çok seviyeli reçete patlatma, birim dönüşüm motoru, yan ürün, proses içi
reçete, eş ürün, müşteri özel ürün varyantı, otomatik alternatif malzeme
ikamesi ve reçete maliyetlendirme ayrı tasarım ve kabul ölçütleri gerektirir.
İlk geçişte miktarların mevcut üç ondalık basamak davranışı ve mevcut
malzeme birimleri korunur. Otomatik varsayım/ikame yapılmaz.

## Kabul ölçütleri

- Ürün oluşturmak reçete oluşturmayı zorunlu kılmaz; reçete ürün olmadan da
  taslak olarak kaydedilebilir.
- Bir ürün birden fazla reçeteye bağlanabilir; varsayılan ve alternatif
  ilişkiler açıkça ayırt edilir. Bir reçete birden fazla ürüne bağlanabilir.
- Firmalar arası ürün, reçete, malzeme ve ilişki kurulamaz.
- Ürün teknik revizyonu ile reçete revizyonu birbirinden bağımsızdır.
- Sipariş belirli ürün/reçete revizyonlarını seçer; plan snapshot'ı katalog
  revizyonundan bağımsız kalır.
- Mevcut ürün varsayılan reçetesi ve sipariş özel reçetesi satır/miktar
  kaybı olmadan dönüştürülür; stok, sipariş ve iş emri kayıtları korunur.
