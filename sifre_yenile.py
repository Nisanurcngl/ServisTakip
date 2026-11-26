from getpass import getpass

from pwdlib import PasswordHash
from sqlalchemy import text

from database import engine

kullanici_adi = input("SSMS'te gördüğün kullanıcı adı: ").strip()
sifre = getpass("Yeni şifre: ")
tekrar = getpass("Yeni şifreyi tekrar gir: ")

if not sifre or sifre != tekrar:
    raise SystemExit("Şifre boş veya iki giriş farklı. Değişiklik yapılmadı.")

with engine.begin() as connection:
    sonuc = connection.execute(
        text("""
            UPDATE dbo.KULLANICI
            SET sifre_hash = :sifre_hash, gecici_sifre_son_tarih = NULL,
                oturum_surumu = oturum_surumu + 1
            WHERE kullanici_adi = :kullanici_adi AND aktif = 1
        """),
        {
            "kullanici_adi": kullanici_adi,
            "sifre_hash": PasswordHash.recommended().hash(sifre),
        },
    )
    if sonuc.rowcount != 1:
        raise SystemExit("Aktif hesap doğrulanamadı. Değişiklik yapılmadı.")

print("Şifre yenilendi.")
