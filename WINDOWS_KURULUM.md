# Windows kurulumu

Bu paket Windows 10/11 üzerinde Docker Desktop ve WSL 2 ile çalışır. Docker
Desktop'ta Linux containers etkin olmalıdır. İlk kurulumda imajların indirilmesi
için internet bağlantısı gerekir.

1. ZIP dosyasını kısa bir yerel klasöre açın (örneğin `C:\ERP`).
2. Docker Desktop'ı başlatıp çalışır duruma gelmesini bekleyin.
3. `windows\BASLAT.cmd` dosyasına çift tıklayın. Windows güvenlik uyarısı
   gösterirse dosyanın kaynağını doğrulayıp çalıştırın.
4. Tarayıcı otomatik açılır. İlk kurulum bağlantısından yönetici kullanıcı adını,
   parolanızı ve firma adını girin. Sonraki açılışlarda aynı bilgilerle giriş yapın.

İlk kurulum boş PostgreSQL veritabanıyla başlar. Yönetici ve ilk firma tarayıcı
üzerinden birlikte oluşturulur. Sonraki firmalar yönetici hesabıyla giriş
yaptıktan sonra sol menüdeki **Firma ekle** bağlantısından oluşturulur.
Mevcut Mac verileri ZIP'e dahil değildir; veri aktarımı
ayrı bir PostgreSQL yedek/geri yükleme işlemidir.

Kapatmak için `powershell -ExecutionPolicy Bypass -File .\windows\DURDUR.ps1`
çalıştırın. `docker compose down` veritabanı ve medya volume'lerini silmez.
Güncellemeden önce bu volume'leri yedekleyin; `docker compose down -v`
komutu verileri siler.

Başlatma betiği ilk çalışmada `.env` içinde rastgele bir gizli anahtar oluşturur.
Bu dosyayı ve Docker volume'lerini saklayın. Uygulama varsayılan olarak yalnız
aynı bilgisayardaki `127.0.0.1:8005` adresinden erişilebilir.
