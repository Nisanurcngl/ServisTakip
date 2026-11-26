# ServisTakip proje gereksinimleri

- Patron, muhasebe ve çalışan rolleri bulunur. Usta, kalfa ve çırak çalışan rolünü paylaşır. Fiyat ve tahsilat alanlarına yalnızca patron ve muhasebe erişir. Yetki hem ekranda hem sunucuda uygulanır.
- Çalışanlar müşteri, araç, servis ve işlem kayıtlarını görebilir, ekleyebilir ve düzenleyebilir.
- Plakayla araç, araç sahibi, varsa bağlı firma ve önceki servisler bulunabilir. Her geliş için ayrı servis kaydı açılır. Güncel arıza ve yapılacak işler o kayda yazılır.
- İşlem geçmişinde tarih, yapılan iş, sökülen ve takılan parçalar, parça markası, işi yapan kişi ve kaydı giren kişi görünür. Bir işlem birden fazla parça içerebilir.
- Dükkân ve yol yardım müdahaleleri ayrı kaydedilir. Yol ücreti finans yetkisiyle görülür ve düzenlenir.
- Veritabanı güncellemeleri mevcut verileri korur. Müşteri verileri, şifreler ve bağlantı bilgileri GitHub'a yüklenmez. Ana dala gönderim için proje sahibinin onayı gerekir.

## Kullanıcı yönetimi

- Patron, **Kullanıcı yetkileri → Kullanıcı ekle** üzerinden çalışan veya muhasebe hesabı açar. ServisTakip geçici şifreyi üretir ve sonuç ekranında gösterir. Patron kullanıcı adını ve geçici şifreyi çalışana özel olarak iletir.
- Geçici şifre 24 saat geçerlidir. Çalışan giriş yaptıktan sonra kendi şifresini belirleyene kadar çalışma alanına erişemez. Daha sonra sol menüdeki **Şifremi değiştir** bağlantısını kullanabilir.
- Şifre unutulursa patron **Hesabı yönet → Geçici şifre oluştur** ile yeni giriş bilgisi verir. Önceki şifre ve açık oturumlar geçersiz olur.
- Patron kullanıcı rolünü değiştirebilir, hesabı pasife alabilir veya yeniden aktifleştirebilir. Pasife alma giriş erişimini kapatır ve geçmiş servis kayıtlarındaki çalışan bilgisini korur. Patron hesapları bu panelden değiştirilemez.

## Kullanıcı yönetimi güncellemesini kurma

1. ServisTakip sunucusunu durdurun ve güncel kodu alın.
2. SSMS'te uygulamanın bağlandığı mevcut veritabanını seçip [kullanıcı yönetimi SQL betiğini](database/kullanici_yonetimi.sql) çalıştırın. Betik iki hesap alanı ekler ve mevcut rol kısıtını üç rolü kapsayacak şekilde yeniler. Gerekirse yeniden çalıştırılabilir.
3. Uygulamayı başlatıp tekrar giriş yapın. Mevcut hesapların şifreleri geçerlidir. Güncellemeden önce açık olan oturumlar yeniden giriş ister.

## Telefonda kullanım

- Genel Bakış’ta plakayı arayın. Araç kartından servis geçmişine gidin veya **Bu araca servis aç** ile yeni kayıt açın.
- Servis detayındaki **Müdahale ekle** düğmesi formu açar. **Dükkân** veya **Yol yardımı** seçip kaydı tamamlayın. Yol ücreti alanını patron ve muhasebe görür.
- ServisTakip bir HTTPS adresinde çalışırken telefonun tarayıcı menüsünden ana ekrana eklenebilir. Giriş ve kayıt işlemleri sunucu bağlantısı gerektirir.

## Windows'ta yerel deneme

1. Proje klasöründeki **ServisTakip-i-Ac.cmd** dosyasına çift tıklayın. Windows bilgisayarda Python, çalışan bir yerel SQL Server varsayılan örneği ve Microsoft ODBC Driver 18 gerekir.
2. İlk açılışta başlatıcı Python paketlerini hazırlar, yerel SQL Server'da `ServisTakipEv` test veritabanını kurar ve bu veritabanında aktif patron hesabı yoksa hesap bilgilerini sorar.
3. Sonraki açılışlarda aynı dosyaya çift tıklayın. Tarayıcı [giriş ekranını](http://127.0.0.1:8787/giris) otomatik açar. ServisTakip kullanılırken başlatıcı penceresi açık kalmalıdır.
