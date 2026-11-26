# ServisTakip deneme yayını

Bu dal, FastAPI uygulamasını SQL Server ile ayrı bir HTTPS deneme ortamında çalıştırmak için hazırlanmıştır.

## Veritabanı

1. Ayrı, boş bir SQL Server deneme veritabanı oluştur.
2. O veritabanını seçip `database/deneme_semasi.sql` dosyasını bir kez çalıştır. Betik yalnızca tablo ve kısıt tanımlarını içerir.
3. Uygulama için ayrı bir SQL hesabı oluştur ve bu hesaba yalnızca deneme veritabanında gerekli okuma ve yazma yetkilerini ver.

## Uygulama

`docker build -t servistakip-deneme .` komutuyla imajı oluştur. Barındırma servisinde HTTP hedef portunu `8000` yap ve dış erişimde HTTPS kullan.

Barındırma servisinin gizli ayarlarına aşağıdaki değerleri ekle.

| Ayar | Değer |
|---|---|
| `SERVISTAKIP_ODBC_CONNECTION_STRING` | Deneme SQL Server adresi ve uygulama hesabı. Bulut bağlantısında `Encrypt=Yes` ve `TrustServerCertificate=No` kullan. |
| `SERVISTAKIP_SESSION_SECRET` | `python -c "import secrets; print(secrets.token_urlsafe(48))"` ile üretilen değer. Sunucu her açıldığında aynı değeri kullanmalı. |
| `SERVISTAKIP_HTTPS_ONLY` | `1`. İmajın varsayılanı budur. |

Örnek bağlantı biçimi

```text
DRIVER={ODBC Driver 18 for SQL Server};SERVER=tcp:<sunucu>,1433;DATABASE=<deneme-veritabani>;UID=<uygulama-hesabi>;PWD=<parola>;Encrypt=Yes;TrustServerCertificate=No;
```

Uygulamayla aynı gizli ayarları kullanan terminalde ilk patron hesabı için `python kullanici_olustur.py` komutunu çalıştır. Çalışan ve muhasebe deneme hesapları için ilgili kullanıcı oluşturma dosyalarını kullan.

Barındırma servisinin verdiği HTTPS adresinde `/giris` sayfasını aç. Patron, muhasebe ve çalışan hesaplarıyla giriş yap. Çalışan hesabıyla servis açabildiğini ve finans ekranına erişemediğini doğrula.

## Windows'ta yerel çalışma

Yerelde Windows kimlik doğrulamasıyla çalışırken varsayılan SQL Server adresi `localhost`. Adlandırılmış bir SQL Server örneği kullanıyorsan `SERVISTAKIP_DB_SERVER` ayarına kendi sunucu ve örnek adını gir. Yerel HTTP geliştirmede `SERVISTAKIP_HTTPS_ONLY` ayarını boş bırak.
