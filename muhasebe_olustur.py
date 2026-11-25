
import getpass
from pwdlib import PasswordHash
from sqlalchemy import text
from database import engine

password_hash = PasswordHash.recommended()

print("İlk muhasebeci hesabını oluştur")
kullanici_adi = input("Muhasebeci kullanıcı adı: ").strip()
ad_soyad = input("Muhasebeci adı soyadı: ").strip()
sifre = getpass.getpass("Şifre: ")
sifre_tekrar = getpass.getpass("Şifre tekrar: ")

if not kullanici_adi or not ad_soyad:
    print("Kullanıcı adı ve ad soyad boş olamaz.")
    raise SystemExit

if len(sifre) < 12:
    print("Şifre en az 12 karakter olmalı.")
    raise SystemExit

if sifre != sifre_tekrar:
    print("Şifreler eşleşmiyor.")
    raise SystemExit

sifre_hash = password_hash.hash(sifre)

with engine.begin() as connection:
    mevcut = connection.execute(
        text("""
            SELECT kullanici_id
            FROM dbo.KULLANICI
            WHERE kullanici_adi = :kullanici_adi
        """),
        {"kullanici_adi": kullanici_adi}
    ).first()

    if mevcut:
        print("Bu kullanıcı adı zaten kullanılıyor.")
        raise SystemExit

    connection.execute(
        text("""
            INSERT INTO dbo.KULLANICI
                (kullanici_adi, sifre_hash, ad_soyad, rol)
            VALUES
                (:kullanici_adi, :sifre_hash, :ad_soyad, 'muhasebe')
        """),
        {
            "kullanici_adi": kullanici_adi,
            "sifre_hash": sifre_hash,
            "ad_soyad": ad_soyad,
        }
    )

print("Muhasebeci hesabı başarıyla oluşturuldu.")
