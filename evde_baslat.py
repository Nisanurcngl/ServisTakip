"""Windows'ta ServisTakip'in yerel deneme kopyasını başlatır."""

import importlib.util
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from secrets import token_urlsafe
from threading import Thread
from urllib.parse import quote_plus

HOST = "127.0.0.1"
PORT = 8787
URL = f"http://{HOST}:{PORT}/giris"
APP_HEADER = "x-servistakip-local"
DB_NAME = "ServisTakipEv"
ROOT = Path(__file__).resolve().parent
PACKAGES = {
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "sqlalchemy": "sqlalchemy",
    "pyodbc": "pyodbc",
    "jinja2": "jinja2",
    "python_multipart": "python-multipart",
    "itsdangerous": "itsdangerous",
    "pwdlib": "pwdlib[argon2]",
    "argon2": "argon2-cffi",
}


def guncelle():
    if not (ROOT / ".git").exists():
        raise RuntimeError("Bu klasör ZIP'ten açılmış. Önce GitHub projesini VS Code ile klonlayın.")

    git = shutil.which("git")
    if not git:
        raise RuntimeError("Güncellemek için Git for Windows kurulu olmalı.")

    def git_bilgisi(*args):
        return subprocess.check_output([git, *args], cwd=ROOT, text=True, encoding="utf-8").strip()

    if git_bilgisi("branch", "--show-current") != "koyu-tema":
        raise RuntimeError("VS Code'da koyu-tema dalına geçip tekrar deneyin.")
    if git_bilgisi("status", "--porcelain"):
        raise RuntimeError("Yerel dosya değişiklikleri var. Önce VS Code'da değişikliklerinizi gözden geçirin ve kaydedin.")

    subprocess.run([git, "pull", "--ff-only", "origin", "koyu-tema"], cwd=ROOT, check=True)
    print("GitHub güncellemesi kontrol edildi. Yerel commitleriniz korunur.")


def baglanti(veritabani):
    return (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=localhost;"
        f"DATABASE={veritabani};"
        "Trusted_Connection=Yes;"
        "TrustServerCertificate=Yes;"
    )


def oturum_anahtari():
    dosya = ROOT / ".env.servistakip-ev"
    try:
        with dosya.open("x", encoding="ascii") as cikti:
            anahtar = token_urlsafe(32)
            cikti.write(anahtar)
    except FileExistsError:
        anahtar = dosya.read_text(encoding="ascii").strip()
    if len(anahtar) < 32:
        raise RuntimeError("Yerel oturum anahtarı okunamadı. .env.servistakip-ev dosyasını kontrol edin.")
    return anahtar


def sql_calistir(connection, dosya):
    betik = (ROOT / "database" / dosya).read_text(encoding="utf-8")
    for komut in re.split(r"(?im)^GO[ \t]*$", betik):
        if komut.strip():
            connection.exec_driver_sql(komut)


def veritabanini_hazirla():
    import pyodbc
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import SQLAlchemyError

    if "ODBC Driver 18 for SQL Server" not in pyodbc.drivers():
        raise RuntimeError("Microsoft ODBC Driver 18 for SQL Server kurulu olmalı.")

    # Önceki kurulum hazırsa master yetkisine ihtiyaç duymadan ev veritabanına bağlan.
    os.environ["SERVISTAKIP_ODBC_CONNECTION_STRING"] = baglanti(DB_NAME)
    from database import engine

    try:
        with engine.connect():
            pass
    except SQLAlchemyError:
        yonetim = create_engine(
            f"mssql+pyodbc:///?odbc_connect={quote_plus(baglanti('master'))}",
            isolation_level="AUTOCOMMIT",
        )
        try:
            with yonetim.connect() as connection:
                connection.exec_driver_sql(
                    f"IF DB_ID(N'{DB_NAME}') IS NULL CREATE DATABASE [{DB_NAME}]"
                )
        except SQLAlchemyError as hata:
            raise RuntimeError(
                f"Yerel SQL Server'a bağlanılamadı veya {DB_NAME} oluşturulamadı. "
                "SQL Server hizmetinin çalıştığını ve Windows hesabının erişimi olduğunu kontrol edin."
            ) from hata
        finally:
            yonetim.dispose()

    try:
        with engine.begin() as connection:
            tablo_sayisi = connection.exec_driver_sql("SELECT COUNT(*) FROM sys.tables").scalar_one()
            if tablo_sayisi == 0:
                print(f"{DB_NAME} ilk kullanım için hazırlanıyor...")
                sql_calistir(connection, "deneme_semasi.sql")

            eksik_tablo = connection.execute(text("""
                SELECT COUNT(*) FROM (VALUES
                    ('ARAC'), ('ISLEM'), ('ISLEM_PARCA'), ('KULLANICI'),
                    ('MUSTERI'), ('MUDAHALE'), ('ODEME'), ('SERVIS')
                ) AS tablolar(ad)
                WHERE OBJECT_ID(N'dbo.' + ad, 'U') IS NULL
            """)).scalar_one()
            if eksik_tablo:
                raise RuntimeError(
                    f"{DB_NAME} eksik bir şemaya sahip. Mevcut tabloları korumak için başlatma durduruldu."
                )

            kullanici_semasi_guncel = connection.exec_driver_sql("""
                SELECT CASE WHEN COL_LENGTH(N'dbo.KULLANICI', N'oturum_surumu') IS NOT NULL
                    AND COL_LENGTH(N'dbo.KULLANICI', N'gecici_sifre_son_tarih') IS NOT NULL
                    THEN 1 ELSE 0 END
            """).scalar_one()
            if not kullanici_semasi_guncel:
                sql_calistir(connection, "kullanici_yonetimi.sql")
    except SQLAlchemyError as hata:
        raise RuntimeError(f"{DB_NAME} hazırlanamadı. SQL Server'da veritabanı erişimini kontrol edin.") from hata

    def patron_var():
        with engine.connect() as connection:
            return connection.exec_driver_sql("""
                SELECT 1 FROM dbo.KULLANICI WHERE rol = N'patron' AND aktif = 1
            """).first() is not None

    if not patron_var():
        print("Evde ilk kez giriş yapmak için bir patron hesabı oluşturun.")
        subprocess.run([sys.executable, "kullanici_olustur.py"], cwd=ROOT, check=True)
        if not patron_var():
            raise RuntimeError("Patron hesabı oluşturulamadı. Başlatıcıyı yeniden açıp tekrar deneyin.")


def acik_mi():
    connection = HTTPConnection(HOST, PORT, timeout=0.5)
    try:
        connection.request("GET", "/giris")
        with connection.getresponse() as response:
            return response.status == 200 and response.getheader(APP_HEADER) == "1"
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


def tarayiciyi_ac():
    for _ in range(30):
        if acik_mi():
            webbrowser.open(URL)
            return
        time.sleep(0.2)


def baslat():
    with socket.socket() as dinleyici:
        if os.name == "nt":
            dinleyici.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            dinleyici.bind((HOST, PORT))
        except OSError as hata:
            if acik_mi():
                webbrowser.open(URL)
                return
            raise RuntimeError(f"{PORT} numaralı yerel bağlantı noktası açılamadı.") from hata

        eksik = [paket for modul, paket in PACKAGES.items() if importlib.util.find_spec(modul) is None]
        if eksik:
            print("Python paketleri yükleniyor...", flush=True)
            subprocess.run([sys.executable, "-m", "pip", "install", *eksik], check=True)

        veritabanini_hazirla()
        os.environ["SERVISTAKIP_SESSION_SECRET"] = oturum_anahtari()

        import uvicorn
        from main import app

        print(f"ServisTakip açılıyor: {URL}\nSiteyi kullanırken bu pencereyi açık bırakın.", flush=True)
        Thread(target=tarayiciyi_ac, daemon=True).start()
        config = uvicorn.Config(app, host=HOST, port=PORT, headers=[(APP_HEADER, "1")])
        sunucu = uvicorn.Server(config)
        sunucu.run(sockets=[dinleyici])
        if not sunucu.started:
            raise RuntimeError("Yerel web sunucusu açılamadı.")


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--guncelle"]:
            if acik_mi():
                raise RuntimeError("Önce açık ServisTakip başlatıcı penceresini kapatıp tekrar deneyin.")
            guncelle()
        else:
            baslat()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as hata:
        print(f"ServisTakip başlatılamadı. {hata}", file=sys.stderr)
        raise SystemExit(1) from None
