# ServisTakip - ER Diagram

MUSTERI
---------
musteri_id PK
musteri_adi
telefon
eposta
adres
vergi_no
musteri_tipi
kayit_tarihi


ARAC
---------
arac_id PK
musteri_id FK
plaka
arac_tipi
marka
model
model_yili
sasi_no
kilometre
kayit_tarihi


SERVIS
---------
servis_id PK
arac_id FK
servise_giris_tarihi
ariza_aciklamasi
kilometre
durum
tahmini_tutar
gerceklesen_tutar
teslim_tarihi
servis_notlari

ISLEM
---------
islem_id PK
servis_id FK
islem_aciklamasi
durum
calisan_id FK
baslangic_tarihi
bitis_tarihi
iscilik_ucreti
islem_notlari

CALISAN
---------
calisan_id PK
ad
soyad
telefon
gorev
aktif_mi
kayit_tarihi

ODEME
---------
odeme_id PK
musteri_id FK
servis_id FK
odeme_tarihi
odeme_tutari
odeme_yontemi
aciklama

PARCA
---------
parca_id PK
parca_adi
kategori
marka
stok_kodu
stok_miktari
birim_alis_fiyati
birim_satis_fiyati
aciklama

SERVIS_PARCA
---------
servis_parca_id PK
servis_id FK
parca_id FK
miktar
birim_fiyat
toplam_tutar

KULLANICI
---------
kullanici_id PK
calisan_id FK
kullanici_adi
sifre_hash
rol_id FK
aktif_mi
kayit_tarihi

ROL
---------
rol_id PK
rol_adi
rol_aciklamasi


ILISKILER
---------

MUSTERI 1 ---- N ARAC

ARAC 1 ---- N SERVIS

SERVIS 1 ---- N ISLEM

CALISAN 1 ---- N ISLEM

SERVIS 1 ---- N ODEME

MUSTERI 1 ---- N ODEME

SERVIS 1 ---- N SERVIS_PARCA

PARCA 1 ---- N SERVIS_PARCA

ROL 1 ---- N KULLANICI