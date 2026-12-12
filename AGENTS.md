# Projede çalışma talimatı

Bu projede her yeni çalışma oturumunun başında, analiz veya değişiklik yapmadan
önce kökteki `PROJE_DURUMU.md` dosyasını tamamen oku. Kullanıcı bunu 2 Aralık
2026 tarihinde açıkça istedi. Notu mevcut kodla karşılaştır; eski bilgiyi
doğrulanmış güncel durum gibi sunma.

- Kaynak gereksinimler bir üst klasördeki PDF'lerdir; envanter ve eşleştirmeler
  `PROJE_DURUMU.md` içindedir. İlgili işe başlamadan ilgili kaynağı incele.
- Kullanıcının yeni talimatları ve kapsam değişiklikleri önceliklidir.
- Kullanıcı bu programı/projeyi “çalıştır” veya “başlat” dediğinde Docker
  Compose ile çalıştır: `docker compose up --build -d`. Bu, 5 Aralık 2026
  tarihli açık kullanıcı talimatıdır. Kullanıcı açıkça başka bir yöntem
  istemedikçe yerel `.venv`/SQLite runserver yöntemini kullanma. Docker
  çalışmıyorsa engeli bildir; sessizce yerel çalıştırmaya geçme. Başlatma
  sonrasında servis durumunu ve HTTP yanıtını doğrula.
- Her anlamlı çalışma sonunda `PROJE_DURUMU.md` dosyasını güncelle: yapılanlar,
  değişen kararlar, doğrulama sonuçları, eksikler ve tam olarak devam edilecek adım.
- Yapılan iş, belgede istenen iş ve önerilen sonraki işi birbirinden ayır.
  Önerileri kullanıcı tarafından onaylanmış karar gibi kaydetme.
- Test yapılmadıysa veya bir kaynak okunamadıysa açıkça belirt. İki demo testinin
  geçmesi tüm ERP gereksinimlerinin tamamlandığı anlamına gelmez.
- Oturum sonunda güncel durumu bırak; yalnızca sohbet geçmişine güvenme.
