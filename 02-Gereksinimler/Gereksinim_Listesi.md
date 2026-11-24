# ServisTakip - Gereksinim Listesi

## 1. Müşteri Yönetimi
### 1.1 Müşteri Kaydı Oluşturma
Sistem, yeni bir müşterinin sisteme kaydedilmesini sağlamalıdır.

### 1.2 Müşteri Bilgilerini Görüntüleme
Sistem, kayıtlı müşterinin bilgilerini görüntüleyebilmelidir.

### 1.3 Müşteri Bilgilerini Güncelleme
Sistem, müşteri bilgilerinin güncellenmesine izin vermelidir.

### 1.4 Müşteri Arama
Sistem, kayıtlı müşterilerin aranabilmesini sağlamalıdır.

## 2. Araç Yönetimi
### 2.1 Araç Kaydı Oluşturma
Sistem, yeni bir aracın sisteme kaydedilmesini sağlamalıdır.

Araç kaydında aşağıdaki bilgilerin tutulması planlanmaktadır:
- Plaka
- Araç tipi
- Marka
- Model
- Model yılı
- Şasi numarası
- Kilometre
- Müşteri bilgisi
- Kayıt tarihi

### 2.2 Araç Bilgilerini Görüntüleme
Sistem, kayıtlı aracın bilgilerinin görüntülenmesini sağlamalıdır.

### 2.3 Araç Bilgilerini Güncelleme
Sistem, araç bilgilerinin güncellenmesine izin vermelidir.

### 2.4 Araç Arama
Sistem, araçların plaka veya müşteri bilgisi üzerinden aranabilmesini sağlamalıdır.

### 2.5 Araç Servis Geçmişini Görüntüleme
Sistem, seçilen aracın geçmiş servis kayıtlarının görüntülenmesini sağlamalıdır.

## 3. Servis Yönetimi
### 3.1 Servis Kaydı Oluşturma
Sistem, bir araç için yeni servis kaydı oluşturulmasını sağlamalıdır.

Servis kaydında aşağıdaki bilgilerin tutulması planlanmaktadır:
- Servis kayıt numarası
- Araç
- Servise giriş tarihi
- Müşteri şikayeti / arıza açıklaması
- Kilometre
- Servis durumu
- Yapılacak işlemin açıklaması
- Tahmini tutar
- Gerçekleşen tutar
- Teslim tarihi
- Servis notları

### 3.2 Servis Durumu Güncelleme
Sistem, servis kaydının durumunun güncellenmesini sağlamalıdır.

Örnek durumlar:
- Bekliyor
- İnceleniyor
- Onay Bekliyor
- Tamirde
- Parça Bekleniyor
- Tamamlandı
- Teslim Edildi
- İptal

### 3.3 Servis Kaydını Görüntüleme
Sistem, seçilen servis kaydına ait bilgilerin görüntülenmesini sağlamalıdır.

### 3.4 Servis Kaydını Güncelleme
Sistem, servis kaydındaki bilgilerin güncellenmesine izin vermelidir.

### 3.5 Araç Servis Geçmişini Görüntüleme
Sistem, bir araca ait geçmiş servis kayıtlarının görüntülenmesini sağlamalıdır.

## 4. İşlem Yönetimi
### 4.1 İşlem Kaydı Oluşturma
Sistem, bir servis kaydı kapsamında yapılan işlemlerin kaydedilmesini sağlamalıdır.

İşlem kaydında aşağıdaki bilgilerin tutulması planlanmaktadır:
- İşlem numarası
- Servis kaydı
- İşlem açıklaması
- İşlemin durumu
- İşlemi gerçekleştiren çalışan
- Başlangıç tarihi
- Bitiş tarihi
- İşçilik ücreti
- İşlem notları

### 4.2 İşlem Durumu Güncelleme
Sistem, işlemin durumunun güncellenmesini sağlamalıdır.

Örnek durumlar:
- Bekliyor
- Devam Ediyor
- Tamamlandı
- İptal

### 4.3 İşlem Bilgilerini Görüntüleme
Sistem, servis kapsamında yapılan işlemlerin görüntülenmesini sağlamalıdır.

### 4.4 İşlem Bilgilerini Güncelleme
Sistem, işlem bilgilerinin güncellenmesine izin vermelidir.

### 4.5 Servis İşlem Geçmişini Görüntüleme
Sistem, bir servis kaydında gerçekleştirilen işlemlerin geçmişinin görüntülenmesini sağlamalıdır.

## 5. Parça Yönetimi
### 5.1 Parça Kaydı Oluşturma
Sistem, yeni parçaların sisteme kaydedilmesini sağlamalıdır.

Parça kaydında aşağıdaki bilgilerin tutulması planlanmaktadır:
- Parça numarası
- Parça adı
- Parça kategorisi
- Marka
- Stok kodu
- Stok miktarı
- Birim alış fiyatı
- Birim satış fiyatı
- Tedarikçi
- Parça açıklaması

### 5.2 Parça Bilgilerini Görüntüleme
Sistem, kayıtlı parçaların bilgilerinin görüntülenmesini sağlamalıdır.

### 5.3 Parça Bilgilerini Güncelleme
Sistem, parça bilgilerinin güncellenmesine izin vermelidir.

### 5.4 Parça Arama
Sistem, parçaların parça adı, stok kodu veya parça numarası üzerinden aranabilmesini sağlamalıdır.

### 5.5 Stok Takibi
Sistem, parçaların mevcut stok miktarının takip edilmesini sağlamalıdır.

### 5.6 Serviste Kullanılan Parça Kaydı
Sistem, bir servis kapsamında kullanılan parçaların kaydedilmesini sağlamalıdır.

Kullanılan parça kaydında:
- Servis kaydı
- Parça
- Kullanılan miktar
- Birim fiyat
- Toplam tutar

bilgileri tutulmalıdır.

### 5.7 Stok Hareketlerinin Takibi
Sistem, parça stokundaki giriş ve çıkış hareketlerinin takip edilebilmesini sağlamalıdır.

## 6. Ödeme Yönetimi
### 6.1 Ödeme Kaydı Oluşturma
Sistem, bir servis veya müşteri hesabı için yapılan ödemelerin kaydedilmesini sağlamalıdır.

Ödeme kaydında aşağıdaki bilgilerin tutulması planlanmaktadır:
- Ödeme numarası
- İlgili müşteri
- İlgili servis kaydı
- Ödeme tarihi
- Ödeme tutarı
- Ödeme yöntemi
- Açıklama

### 6.2 Ödeme Bilgilerini Görüntüleme
Sistem, kayıtlı ödemelerin görüntülenmesini sağlamalıdır.

### 6.3 Ödeme Bilgilerini Güncelleme
Sistem, ödeme bilgilerinin güncellenmesine izin vermelidir.

### 6.4 Ödeme Silme / İptal Etme
Sistem, hatalı veya geçersiz ödeme kayıtlarının silinebilmesini veya iptal edilebilmesini sağlamalıdır.

### 6.5 Servis Ödeme Durumunu Görüntüleme
Sistem, bir servis için toplam tutarı, ödenen tutarı ve kalan tutarı gösterebilmelidir.

### 6.6 Müşteri Bakiye Takibi
Sistem, müşterinin toplam borç, ödeme ve kalan bakiye bilgilerinin görüntülenmesini sağlamalıdır.

### 6.7 Ödeme Geçmişi
Sistem, seçilen müşterinin geçmiş ödeme kayıtlarının görüntülenmesini sağlamalıdır.

## 7. Kullanıcı ve Yetkilendirme
### 7.1 Kullanıcı Hesabı Oluşturma
Sistem, sisteme erişecek kullanıcıların oluşturulmasını sağlamalıdır.

Kullanıcı kaydında aşağıdaki bilgilerin tutulması planlanmaktadır:
- Kullanıcı ID
- Ad
- Soyad
- Kullanıcı adı
- E-posta
- Telefon
- Rol
- Hesap durumu
- Kayıt tarihi

### 7.2 Kullanıcı Girişi
Sistem, kullanıcıların kullanıcı adı/e-posta ve parola bilgileri ile sisteme giriş yapmasını sağlamalıdır.

### 7.3 Rol Yönetimi
Sistem, kullanıcılara rol atanmasını sağlamalıdır.

Başlangıçta aşağıdaki rollerin bulunması planlanmaktadır:
- Yönetici
- Servis Sorumlusu
- Teknisyen
- Muhasebe

### 7.4 Yetkilendirme
Sistem, kullanıcıların rollerine göre erişebileceği işlevleri ve bilgileri sınırlandırmalıdır.

### 7.5 Kullanıcı Bilgilerini Güncelleme
Sistem, kullanıcı bilgilerinin güncellenmesine izin vermelidir.

### 7.6 Kullanıcı Hesabını Pasifleştirme
Sistem, kullanıcı hesabının silinmesi yerine gerektiğinde pasifleştirilebilmesini sağlamalıdır.

### 7.7 Kullanıcı İşlemlerinin Takibi
Sistem, önemli kullanıcı işlemlerinin kim tarafından ve ne zaman gerçekleştirildiğinin takip edilebilmesini sağlamalıdır.

## 8. Raporlama
### 8.1 Servis Özeti
Sistem, belirli bir tarih aralığındaki servis kayıtlarının özetini gösterebilmelidir.

Raporda aşağıdaki bilgilerin bulunması planlanmaktadır:
- Toplam servis sayısı
- Devam eden servis sayısı
- Tamamlanan servis sayısı
- İptal edilen servis sayısı

### 8.2 Finansal Özet
Sistem, belirli bir tarih aralığındaki finansal hareketlerin özetini gösterebilmelidir.

Raporda aşağıdaki bilgilerin bulunması planlanmaktadır:
- Toplam servis tutarı
- Toplam alınan ödeme
- Bekleyen ödeme
- Müşteri bakiyeleri

### 8.3 Müşteri Raporu
Sistem, müşterilerin servis ve ödeme bilgilerinin özetlenmesini sağlamalıdır.

### 8.4 Araç Raporu
Sistem, araçların servis geçmişi ve ilgili bilgilerine ilişkin özet rapor oluşturabilmelidir.

### 8.5 Parça ve Stok Raporu
Sistem, parça stok miktarları ve stok hareketlerine ilişkin rapor sunabilmelidir.

### 8.6 Tarih Aralığına Göre Raporlama
Sistem, raporların belirli bir tarih aralığı seçilerek görüntülenmesini sağlamalıdır.

### 8.7 Dashboard
Sistem, işletme sahibinin önemli operasyonel ve finansal bilgileri tek ekrandan görebileceği bir dashboard sunmalıdır.

## 9. Bildirimler
### 9.1 Servis Durumu Bildirimi
Sistem, servis kaydının durumunda önemli bir değişiklik olduğunda
ilgili kullanıcıya bildirim gösterebilmelidir.

### 9.2 Ödeme Bildirimi
Sistem, bekleyen veya vadesi yaklaşan ödemeler hakkında
ilgili kullanıcıya bildirim gösterebilmelidir.

### 9.3 Stok Bildirimi
Sistem, belirlenen kritik stok seviyesinin altına düşen parçalar
hakkında ilgili kullanıcıya bildirim gösterebilmelidir.

### 9.4 Sistem İçi Bildirimler
Sistem, kullanıcıların önemli bildirimleri sistem içerisinde
görüntüleyebilmesini sağlamalıdır.

### 9.5 Bildirim Durumu
Sistem, bildirimlerin okunmuş veya okunmamış olarak
işaretlenmesini sağlamalıdır.

## 10. Sistem Gereksinimleri
## 10. Sistem Gereksinimleri

### 10.1 Web Tabanlı Kullanım

Sistem ilk aşamada web tabanlı olarak geliştirilecektir. Kullanıcılar sisteme bir web tarayıcısı üzerinden erişebilmelidir.

### 10.2 Mobil Uyumluluk

Sistem, telefon, tablet ve bilgisayar gibi farklı ekran boyutlarına uyum sağlayacak şekilde responsive olarak tasarlanmalıdır.

### 10.3 Kullanılabilirlik

Sistem, teknik bilgisi sınırlı kullanıcıların da kolayca kullanabileceği sade, anlaşılır ve kullanıcı dostu bir arayüze sahip olmalıdır.

### 10.4 Kimlik Doğrulama

Sistem, kullanıcıların güvenli şekilde giriş yapmasını sağlamalıdır.

### 10.5 Yetkilendirme

Sistem, kullanıcıların rollerine göre erişebileceği ekranları, bilgileri ve işlemleri sınırlandırmalıdır.

### 10.6 Veri Güvenliği

Sistem, kullanıcı ve işletme verilerinin yetkisiz erişime karşı korunmasını sağlamalıdır.

### 10.7 Veri Bütünlüğü

Sistem, hatalı, eksik veya geçersiz verilerin sisteme kaydedilmesini mümkün olduğunca engellemelidir.

### 10.8 Veri Yedekleme

Sistemde bulunan verilerin düzenli olarak yedeklenebilmesi ve gerektiğinde geri yüklenebilmesi sağlanmalıdır.

### 10.9 Performans

Sistem, kullanıcıların temel işlemleri makul bir sürede gerçekleştirebileceği şekilde tasarlanmalıdır.

### 10.10 İzlenebilirlik

Sistem, önemli veri ve kullanıcı işlemlerinin kim tarafından ve ne zaman gerçekleştirildiğinin takip edilebilmesini sağlamalıdır.

### 10.11 Ölçeklenebilirlik

Sistem, ileride yeni kullanıcıların, müşterilerin, araçların ve özelliklerin eklenmesine uygun bir yapıda tasarlanmalıdır.

### 10.12 API Tabanlı Mimari

Sistemin backend yapısı, frontend ile API aracılığıyla iletişim kuracak şekilde tasarlanmalıdır.

### 10.13 Gelecekte Mobil Uygulama Desteği

Sistemin backend ve API yapısı, ilerleyen aşamalarda Android ve iOS için mobil uygulama geliştirilmesine uygun olacak şekilde tasarlanmalıdır.

### 10.14 Hata Yönetimi

Sistem, oluşabilecek hataların kullanıcıya anlaşılır şekilde bildirilmesini ve teknik hataların gerektiğinde kayıt altına alınmasını sağlamalıdır.

### 10.15 Bakım ve Güncelleme

Sistem, ilerleyen dönemlerde yeni özelliklerin eklenebilmesine ve mevcut özelliklerin güncellenebilmesine uygun bir yapıda geliştirilmelidir.

### 10.16 Konfigürasyon ve Sürüm Takibi

Sistemin kaynak kodu, dokümanları ve diğer önemli bileşenleri sürüm kontrolü ve konfigürasyon yönetimi süreçleri kapsamında takip edilmelidir.

### 10.17 Test Edilebilirlik

Sistemin temel işlevleri, geliştirme sonrasında test edilebilecek şekilde tasarlanmalıdır.

### 10.18 Ortam Ayrımı

Geliştirme, test ve canlı kullanım ortamlarının gerektiğinde birbirinden ayrılabilmesine uygun bir yapı oluşturulmalıdır.
