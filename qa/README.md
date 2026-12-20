# Tarayıcı kabul testi

Proje kökünde güncel Compose web imajı ve çalışan PostgreSQL gerekir.
Ana makinede Firefox, Selenium içeren .venv ve geckodriver kullanılır.
GECKODRIVER ortam değişkeni varsayılan /snap/bin/firefox.geckodriver
yolunu değiştirir. Python optimizasyonunu etkinleştirmeyin.

```bash
docker compose build web
docker compose run --rm --no-deps -T web python manage.py test
bash qa/run_browser.sh
```

Son komut geçici bir Compose konteyneri ve rastgele adlı PostgreSQL test
veritabanı açar. 127.0.0.1 üzerinde 18963 portunun boş olması gerekir.
Tek kullanımlık test hesabıyla 5444 siparişi planlamaya gönderilir.
20 sac stoktan ayrılır. Talep edilen 44 sacın 40'ı kabul edilir. Reddedilen
4 sac yerine teslim alınır. Plan ve rezervasyon ekranları kontrol edilir. Numaralı iş emri açılır, plan kilidi doğrulanır ve emir gerekçeyle iptal edilir.
Test sona erdiğinde geçici veritabanının kaldırıldığı da denetlenir.
Hatalı akışta sunucunun kapanması için 100 saniyeye kadar beklenebilir.

Ardından yeni iş emrine zaman ayrılır. Takvimden emre dönülür. İki
vardiyada 3 ve 5 adet bildirilir. Her bildirim onaylanır ve sevk edilir.
Tamamlanmış sipariş, 64 sac tüketimi ve iki vardiyalı rapor kontrol edilir.
