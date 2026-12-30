from fastapi import FastAPI, Form, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from pwdlib import PasswordHash
from database import engine
import os
import re
from secrets import compare_digest, token_urlsafe
from decimal import Decimal
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

project_directory = Path(__file__).resolve().parent
password_hash = PasswordHash.recommended()

app = FastAPI()

SIFRE_DEGISTIRME_YOLU = "/sifremi-degistir"
HESAP_YONETIMI_YOLU = "/kullanici-yetkileri"
GECICI_SIFRE_SAAT = 24


def aktif_kullanici(kullanici_id: int):
    with engine.connect() as connection:
        return connection.execute(
            text("""
                SELECT rol, ad_soyad, oturum_surumu, gecici_sifre_son_tarih,
                       CASE WHEN gecici_sifre_son_tarih <= SYSUTCDATETIME()
                            THEN 1 ELSE 0 END AS gecici_sifre_suresi_doldu
                FROM dbo.KULLANICI
                WHERE kullanici_id = :kullanici_id AND aktif = 1
            """),
            {"kullanici_id": kullanici_id},
        ).mappings().one_or_none()


@app.middleware("http")
async def giris_kontrol(request: Request, call_next):
    yol = request.url.path

    if yol in {"/kapak", "/giris", "/cikis", "/static"} or yol.startswith("/static/"):
        return await call_next(request)

    kullanici_id = request.session.get("kullanici_id")
    if not kullanici_id:
        hedef = "/kapak" if yol == "/" else "/giris"
        return RedirectResponse(url=hedef, status_code=303)

    kullanici = await run_in_threadpool(aktif_kullanici, kullanici_id)
    rol = kullanici["rol"] if kullanici else None
    if (
        rol not in ROLLER
        or request.session.get("oturum_surumu") != kullanici["oturum_surumu"]
        or kullanici["gecici_sifre_suresi_doldu"]
    ):
        request.session.clear()
        return RedirectResponse(url="/giris", status_code=303, headers={"Cache-Control": "no-store"})

    if kullanici["gecici_sifre_son_tarih"] is not None and yol != SIFRE_DEGISTIRME_YOLU:
        return RedirectResponse(url=SIFRE_DEGISTIRME_YOLU, status_code=303, headers={"Cache-Control": "no-store"})

    request.state.kullanici = kullanici
    request.state.rol = rol
    request.state.finans_yetkisi = rol in {"patron", "muhasebe"}

    if (
        (yol in {"/odemeler", "/odeme-ekle"} or yol.startswith("/odeme/"))
        and not request.state.finans_yetkisi
    ):
        return JSONResponse(
            {"detail": "Bu işlem için finans yetkisi gerekiyor."},
            status_code=403,
        )

    return await call_next(request)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ["SERVISTAKIP_SESSION_SECRET"],
    same_site="lax",
    https_only=False
)



app.mount(
    "/static",
    StaticFiles(directory=project_directory / "static"),
    name="static"
)

ROLLER = {"patron": "Patron", "muhasebe": "Muhasebe", "calisan": "Çalışan"}
DURUMLAR = {
    "progress": "İşlemde",
    "wait": "Bekliyor",
    "done": "Tamamlandı",
    "delivered": "Teslim edildi",
}
DURUM_KODLARI = {
    "işlemde": "progress", "islemde": "progress", "devam ediyor": "progress",
    "devam eden": "progress", "beklemede": "wait", "bekliyor": "wait",
    "tamamlandı": "done", "tamamlandi": "done", "bitti": "done", "biten": "done",
    "teslim edildi": "delivered",
}
AYLAR = ("Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara")
SON_SERVIS_ADEDI = 6


def kayit_durumu(deger):
    anahtar = (deger or "").strip().casefold().replace("\u0307", "")
    kod = DURUM_KODLARI.get(anahtar, "wait")
    return kod, DURUMLAR[kod] if anahtar in DURUM_KODLARI or not anahtar else deger


def tarih_goster(deger):
    if not deger:
        return "—"
    return f"{deger.day:02d} {AYLAR[deger.month - 1]} {deger.year}"


def para_goster(deger):
    if deger is None:
        return "—"
    tutar = f"{deger:,.2f}".translate(str.maketrans(",.", ".,"))
    return f"₺{tutar}"


def calisma_alani_baglam(request: Request):
    rol = getattr(request.state, "rol", None)
    if not rol:
        return {}

    tablolar = {
        "servisler": "SERVIS", "musteriler": "MUSTERI", "araclar": "ARAC",
        "islemler": "ISLEM",
    }
    if request.state.finans_yetkisi:
        tablolar["odemeler"] = "ODEME"
    if rol == "patron":
        tablolar["yetkiler"] = "KULLANICI"

    # Tablo ve sütun adları işlev içindeki sabitlerden gelir.
    sql = ", ".join(
        f"(SELECT COUNT_BIG(*) FROM dbo.{tablo}) AS {ad}" for ad, tablo in tablolar.items()
    )
    with engine.connect() as connection:
        sayilar = dict(connection.execute(text(f"SELECT {sql}")).mappings().one())

    sayilar["genel"] = min(sayilar["servisler"], SON_SERVIS_ADEDI)
    return {
        "menu_sayilari": sayilar,
        "calisma_tarihi": datetime.now(timezone(timedelta(hours=3))).date(),
    }


templates = Jinja2Templates(
    directory=project_directory / "templates",
    context_processors=[calisma_alani_baglam],
)
templates.env.globals.update(kayit_durumu=kayit_durumu, durumlar=DURUMLAR, roller=ROLLER)
templates.env.filters.update(tarih=tarih_goster, para=para_goster)


@app.get("/servisler", response_class=HTMLResponse)
@app.get("/", response_class=HTMLResponse)
def ana_sayfa(request: Request):
    servisler_sayfasi = request.url.path == "/servisler"
    finans_goster = request.state.finans_yetkisi
    finans_sutunu = ""
    odeme_baglantisi = ""

    if finans_goster:
        finans_sutunu = """,
            CASE
                WHEN s.gerceklesen_tutar IS NULL THEN NULL
                WHEN s.gerceklesen_tutar > COALESCE(o.toplam, 0)
                    THEN s.gerceklesen_tutar - COALESCE(o.toplam, 0)
                ELSE 0
            END AS kalan_bakiye
        """
        odeme_baglantisi = """
            OUTER APPLY (
                SELECT SUM(tutar) AS toplam
                FROM dbo.ODEME
                WHERE servis_id = s.servis_id
            ) AS o
        """

    with engine.connect() as connection:
        servisler = connection.execute(
            text(f"""
                SELECT s.servis_id, s.servise_giris_tarihi,
                       s.ariza_aciklamasi, s.durum,
                       a.plaka, a.marka, a.model, m.musteri_adi
                       {finans_sutunu}
                FROM dbo.SERVIS AS s
                JOIN dbo.ARAC AS a ON a.arac_id = s.arac_id
                JOIN dbo.MUSTERI AS m ON m.musteri_id = a.musteri_id
                {odeme_baglantisi}
                ORDER BY s.servise_giris_tarihi DESC, s.servis_id DESC
            """)
        ).mappings().all()

        if servisler_sayfasi:
            baglam = {"servisler": servisler, "finans_goster": finans_goster}
        else:
            aktiviteler = connection.execute(
                text("""
                    SELECT TOP (6) aktivite.tur, aktivite.aciklama, aktivite.tarih,
                                   a.plaka, s.servis_id
                    FROM (
                        SELECT servis_id, servis_id AS kayit_id, N'Servis' AS tur,
                               ariza_aciklamasi AS aciklama, servise_giris_tarihi AS tarih
                        FROM dbo.SERVIS
                        UNION ALL
                        SELECT servis_id, islem_id, N'İşlem', islem_aciklamasi, baslangic_tarihi
                        FROM dbo.ISLEM
                    ) AS aktivite
                    JOIN dbo.SERVIS AS s ON s.servis_id = aktivite.servis_id
                    JOIN dbo.ARAC AS a ON a.arac_id = s.arac_id
                    ORDER BY aktivite.tarih DESC, aktivite.kayit_id DESC, aktivite.tur
                """)
            ).mappings().all()

    if servisler_sayfasi:
        return templates.TemplateResponse(request, "servisler.html", baglam)

    servis_akisi = {kod: [] for kod in DURUMLAR}
    for servis in servisler:
        kod, _ = kayit_durumu(servis["durum"])
        servis_akisi[kod].append(servis)

    baglam = {
        "finans_goster": finans_goster,
        "servisler": servisler,
        "son_servisler": servisler[:SON_SERVIS_ADEDI],
        "servis_akisi": servis_akisi,
        "aktiviteler": aktiviteler,
    }
    if finans_goster:
        baglam["toplam_bakiye"] = sum(
            (servis["kalan_bakiye"] or Decimal(0) for servis in servisler), Decimal(0)
        )
    return templates.TemplateResponse(request, "index.html", baglam)


@app.get("/kapak")
async def kapak(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="kapak.html"
    )
@app.get("/giris")
async def giris_sayfasi(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="giris.html",
        context={"hata": None}
    )
@app.post("/giris")
def giris_yap(
    request: Request,
    kullanici_adi: str = Form(...),
    sifre: str = Form(...)
):
    with engine.connect() as connection:
        kullanici = connection.execute(
            text("""
                SELECT kullanici_id, sifre_hash, rol, aktif, oturum_surumu,
                       gecici_sifre_son_tarih,
                       CASE WHEN gecici_sifre_son_tarih <= SYSUTCDATETIME()
                            THEN 1 ELSE 0 END AS gecici_sifre_suresi_doldu
                FROM dbo.KULLANICI
                WHERE kullanici_adi = :kullanici_adi
            """),
            {"kullanici_adi": kullanici_adi.strip()}
        ).mappings().first()

    if (
        not kullanici
        or not kullanici["aktif"]
        or kullanici["rol"] not in ROLLER
        or not password_hash.verify(sifre, kullanici["sifre_hash"])
    ):
        return templates.TemplateResponse(
            request=request,
            name="giris.html",
            context={"hata": "Kullanıcı adı veya şifre hatalı."},
            status_code=401
        )


    if kullanici["gecici_sifre_suresi_doldu"]:
        return templates.TemplateResponse(
            request=request,
            name="giris.html",
            context={"hata": "Geçici şifrenizin süresi doldu. İşletme yöneticinizden yeni bir şifre isteyin."},
            status_code=401,
            headers={"Cache-Control": "no-store"},
        )

    oturum_ac(request, kullanici["kullanici_id"], kullanici["rol"], kullanici["oturum_surumu"])
    hedef = SIFRE_DEGISTIRME_YOLU if kullanici["gecici_sifre_son_tarih"] is not None else "/"
    return RedirectResponse(url=hedef, status_code=303, headers={"Cache-Control": "no-store"})

@app.get("/cikis")
async def cikis_yap(request: Request):
    request.session.clear()
    return RedirectResponse(url="/giris", status_code=303)

def patron_kontrol(request: Request):
    if request.state.rol != "patron":
        raise HTTPException(
            status_code=403,
            detail="Bu işlem için patron yetkisi gerekiyor."
        )


def oturum_ac(request: Request, kullanici_id: int, rol: str, oturum_surumu: int):
    request.session.clear()
    request.session.update(
        kullanici_id=kullanici_id,
        rol=rol,
        oturum_surumu=oturum_surumu,
        hesap_form_anahtari=token_urlsafe(32),
    )


def hesap_form_kontrol(request: Request, form_anahtari: str = Form("")):
    beklenen = request.session.get("hesap_form_anahtari", "")
    if not beklenen or not compare_digest(beklenen.encode(), form_anahtari.encode()):
        raise HTTPException(status_code=403, detail="Formun süresi doldu. Sayfayı yenileyip tekrar deneyin.")


def hesap_sayfasi(request: Request, sablon: str, baglam=None, status_code: int = 200):
    return templates.TemplateResponse(
        request=request,
        name=sablon,
        context=baglam or {},
        status_code=status_code,
        headers={"Cache-Control": "no-store"},
    )


@app.get(SIFRE_DEGISTIRME_YOLU, response_class=HTMLResponse)
def sifre_degistirme_sayfasi(request: Request):
    return hesap_sayfasi(request, "sifre_degistir.html")


@app.post(SIFRE_DEGISTIRME_YOLU, response_class=HTMLResponse, dependencies=[Depends(hesap_form_kontrol)])
def sifre_degistir(
    request: Request,
    mevcut_sifre: str = Form(..., max_length=4096),
    yeni_sifre: str = Form(..., max_length=128),
    yeni_sifre_tekrar: str = Form(..., max_length=128),
):
    kullanici_id = request.session["kullanici_id"]
    oturum_surumu = request.state.kullanici["oturum_surumu"]
    parametreler = {"kullanici_id": kullanici_id, "oturum_surumu": oturum_surumu}
    with engine.connect() as connection:
        mevcut_hash = connection.execute(
            text("""
                SELECT sifre_hash FROM dbo.KULLANICI
                WHERE kullanici_id = :kullanici_id AND aktif = 1 AND oturum_surumu = :oturum_surumu
            """),
            parametreler,
        ).scalar_one_or_none()

    hata = None
    if not mevcut_hash or not password_hash.verify(mevcut_sifre, mevcut_hash):
        hata = "Mevcut şifreniz yanlış. Geçici şifreyle giriş yaptıysanız o şifreyi yazın."
    elif len(yeni_sifre) < 12 or not yeni_sifre.strip():
        hata = "Yeni şifreniz en az 12 karakter olmalı."
    elif yeni_sifre != yeni_sifre_tekrar:
        hata = "Yeni şifreler eşleşmiyor."
    elif yeni_sifre == mevcut_sifre:
        hata = "Mevcut şifrenizden farklı bir şifre seçin."

    if hata:
        return hesap_sayfasi(request, "sifre_degistir.html", {"hata": hata}, 400)

    parametreler["sifre_hash"] = password_hash.hash(yeni_sifre)
    with engine.begin() as connection:
        yeni_surumu = connection.execute(
            text("""
                UPDATE dbo.KULLANICI
                SET sifre_hash = :sifre_hash, gecici_sifre_son_tarih = NULL,
                    oturum_surumu = oturum_surumu + 1
                OUTPUT INSERTED.oturum_surumu
                WHERE kullanici_id = :kullanici_id AND aktif = 1 AND oturum_surumu = :oturum_surumu
                  AND (gecici_sifre_son_tarih IS NULL OR gecici_sifre_son_tarih > SYSUTCDATETIME())
            """),
            parametreler,
        ).scalar_one_or_none()

    if yeni_surumu is None:
        request.session.clear()
        return RedirectResponse(url="/giris", status_code=303)

    oturum_ac(request, kullanici_id, request.state.rol, yeni_surumu)
    return hesap_sayfasi(request, "sifre_degistir.html", {"kaydedildi": True})


FINANS_ALANLARI = {
    "tahmini_tutar", "gerceklesen_tutar", "iscilik_ucreti", "yol_ucreti",
}
async def finans_formu(request: Request) -> frozenset[str]:
    form = await request.form()
    alanlar = FINANS_ALANLARI.intersection(form.keys())

    if alanlar and not request.state.finans_yetkisi:
        raise HTTPException(
            status_code=403,
            detail="Finansal alanları yalnızca patron ve muhasebe düzenleyebilir.",
        )

    return frozenset(alanlar)
def gorunur_kayit(request: Request, kayit):
    if request.state.finans_yetkisi:
        return kayit

    return {
        alan: None if alan in FINANS_ALANLARI else deger
        for alan, deger in kayit.items()
    }
@app.get("/musteri-ekle", response_class=HTMLResponse)
def musteri_ekle_sayfasi(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="musteri_ekle.html",
        context={}
    )
@app.get("/arac/{arac_id}", response_class=HTMLResponse)
def arac_detay(request: Request, arac_id: int):

    with engine.connect() as connection:

        arac_sql = text("""
            SELECT
                a.arac_id,
                a.plaka,
                a.firma_adi,
                a.arac_tipi,
                a.marka,
                a.model,
                a.model_yili,
                a.sasi_no,
                a.kilometre,
                a.kayit_tarihi,
                m.musteri_id,
                m.musteri_adi,
                k.ad_soyad AS kaydeden_adi
            FROM dbo.ARAC AS a
            JOIN dbo.MUSTERI AS m
                ON a.musteri_id = m.musteri_id
                        LEFT JOIN dbo.KULLANICI AS k
                ON k.kullanici_id = a.kaydeden_kullanici_id    
            WHERE a.arac_id = :arac_id;
        """)

        arac_result = connection.execute(
            arac_sql,
            {"arac_id": arac_id}
        )

        arac = arac_result.mappings().first()

        if not arac:
            raise HTTPException(
                status_code=404,
                detail="Araç bulunamadı."
            )

        servis_sql = text("""
            SELECT
                servis_id,
                servise_giris_tarihi,
                ariza_aciklamasi,
                kilometre,
                durum,
                tahmini_tutar,
                gerceklesen_tutar,
                teslim_tarihi,
                servis_notlari
            FROM dbo.SERVIS
            WHERE arac_id = :arac_id
            ORDER BY servis_id DESC;
        """)

        servis_result = connection.execute(
            servis_sql,
            {"arac_id": arac_id}
        )

        servisler = servis_result.mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="arac_detay.html",
                context={
            "arac": arac,
            "servisler": [gorunur_kayit(request, s) for s in servisler],
            "guncellendi": request.query_params.get("guncellendi") == "1",
        }
    )

@app.get("/musteri-ara", response_class=HTMLResponse)
@app.get("/musteriler", response_class=HTMLResponse)
def musterileri_listele(request: Request, q: str = ""):
    q = q.strip()
    with engine.connect() as connection:
        musteriler = connection.execute(
            text("""
                SELECT musteri_id, musteri_adi, telefon, eposta, adres,
                       vergi_no, musteri_tipi, kayit_tarihi
                FROM dbo.MUSTERI
                WHERE :arama_bos = 1 OR musteri_adi LIKE :arama OR telefon LIKE :arama
                ORDER BY musteri_id DESC
            """),
            {"arama_bos": int(not q), "arama": f"%{q}%"},
        ).mappings().all()

    return templates.TemplateResponse(
        request=request, name="musteriler.html", context={"musteriler": musteriler, "q": q}
    )


def musteri_kaydini_getir(connection, musteri_id: int):
    musteri = connection.execute(
        text("""
            SELECT musteri_id, musteri_adi, telefon, eposta, adres, vergi_no, musteri_tipi, kayit_tarihi
            FROM dbo.MUSTERI
            WHERE musteri_id = :musteri_id
        """),
        {"musteri_id": musteri_id},
    ).mappings().one_or_none()
    if musteri is None:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı.")
    return musteri


@app.get("/musteri/{musteri_id}", response_class=HTMLResponse)
def musteri_detay(request: Request, musteri_id: int):
    with engine.connect() as connection:
        musteri = musteri_kaydini_getir(connection, musteri_id)

        arac_sql = text("""
            SELECT
                arac_id,
                plaka,
                arac_tipi,
                marka,
                model,
                model_yili,
                sasi_no,
                kilometre,
                kayit_tarihi
            FROM dbo.ARAC
            WHERE musteri_id = :musteri_id
            ORDER BY arac_id DESC;
        """)

        arac_result = connection.execute(
            arac_sql,
            {"musteri_id": musteri_id}
        )

        araclar = arac_result.mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="musteri_detay.html",
        context={
            "musteri": musteri,
            "araclar": araclar,
            "guncellendi": request.query_params.get("guncellendi") == "1",
        }
    )

@app.get("/musteri/{musteri_id}/duzenle", response_class=HTMLResponse)
def musteri_duzenleme_sayfasi(request: Request, musteri_id: int):
    with engine.connect() as connection:
        musteri = musteri_kaydini_getir(connection, musteri_id)
    return templates.TemplateResponse(request, "musteri_ekle.html", {"musteri": musteri})


@app.post("/musteri/{musteri_id}/duzenle", dependencies=[Depends(hesap_form_kontrol)])
def musteri_duzenle(
    request: Request,
    musteri_id: int,
    musteri_adi: str = Form(..., max_length=100),
    telefon: str = Form("", max_length=20),
    eposta: str = Form("", max_length=100),
    adres: str = Form("", max_length=250),
    vergi_no: str = Form("", max_length=20),
    musteri_tipi: str = Form("", max_length=50),
):
    musteri = {
        "musteri_id": musteri_id,
        "musteri_adi": musteri_adi.strip(),
        "telefon": telefon.strip() or None,
        "eposta": eposta.strip() or None,
        "adres": adres.strip() or None,
        "vergi_no": vergi_no.strip() or None,
        "musteri_tipi": musteri_tipi.strip() or None,
    }
    if not musteri["musteri_adi"]:
        return templates.TemplateResponse(
            request, "musteri_ekle.html",
            {"musteri": musteri, "hata": "Müşteri adını girin."}, status_code=422,
        )

    with engine.begin() as connection:
        sonuc = connection.execute(
            text("""
                UPDATE dbo.MUSTERI
                SET musteri_adi = :musteri_adi, telefon = :telefon, eposta = :eposta,
                    adres = :adres, vergi_no = :vergi_no, musteri_tipi = :musteri_tipi
                OUTPUT INSERTED.musteri_id
                WHERE musteri_id = :musteri_id
            """),
            musteri,
        ).scalar_one_or_none()
    if sonuc is None:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı.")
    return RedirectResponse(url=f"/musteri/{musteri_id}?guncellendi=1", status_code=303)


@app.post("/musteriler")
def musteri_ekle(
    request: Request,
    musteri_adi: str = Form(..., max_length=100),
    telefon: str = Form(""),
    eposta: str = Form(""),
    adres: str = Form(""),
    vergi_no: str = Form(""),
    musteri_tipi: str = Form("")
):

    musteri_adi = musteri_adi.strip()
    if not musteri_adi:
        raise HTTPException(status_code=422, detail="Müşteri adını girin.")

    sql = text("""
        INSERT INTO dbo.MUSTERI
        (
            musteri_adi,
            telefon,
            eposta,
            adres,
            vergi_no,
            musteri_tipi,
            kayit_tarihi
        )
        OUTPUT INSERTED.musteri_id
        VALUES
        (
            :musteri_adi,
            :telefon,
            :eposta,
            :adres,
            :vergi_no,
            :musteri_tipi,
            GETDATE()
        );
    """)

    with engine.begin() as connection:
        result = connection.execute(
            sql,
            {
                "musteri_adi": musteri_adi,
                "telefon": telefon.strip() or None,
                "eposta": eposta.strip() or None,
                "adres": adres.strip() or None,
                "vergi_no": vergi_no.strip() or None,
                "musteri_tipi": musteri_tipi.strip() or None,
            }
        )

        musteri_id = result.scalar_one()

    return templates.TemplateResponse(
        request=request,
        name="musteri_ekle.html",
        context={"mesaj": "Müşteri kaydedildi.", "musteri_id": musteri_id},
    )


@app.get("/arac-ekle")
def arac_ekle_sayfasi(request: Request, plaka: str = ""):
    with engine.connect() as connection:
        musteriler = arac_sahibi_secenekleri(connection)

    return templates.TemplateResponse(
        request=request,
        name="arac_ekle.html",
        context={"musteriler": musteriler, "plaka": plaka},
    )


def arac_sahibi_secenekleri(connection):
    return connection.execute(
        text("SELECT musteri_id, musteri_adi FROM dbo.MUSTERI ORDER BY musteri_adi, musteri_id")
    ).mappings().all()


def normalize_plaka(plaka: str):
    return "".join(plaka.split()).upper()


def plakayi_kontrol_et(connection, plaka: str, haric_arac_id: int = 0):
    return connection.execute(
        text("""
            SELECT TOP (1) arac_id
            FROM dbo.ARAC WITH (UPDLOCK, HOLDLOCK)
            WHERE REPLACE(plaka, N' ', N'') COLLATE Latin1_General_100_CI_AS = :plaka
              AND arac_id <> :haric_arac_id
            ORDER BY arac_id DESC
        """),
        {"plaka": plaka, "haric_arac_id": haric_arac_id},
    ).scalar_one_or_none()


@app.post("/arac-ekle")
def arac_ekle(
    request: Request,
    musteri_id: int | None = Form(None),
    yeni_musteri_adi: str = Form("", max_length=100),
    yeni_musteri_telefon: str = Form("", max_length=20),
    plaka: str = Form(...),
    arac_tipi: str = Form(...),
    marka: str = Form(...),
    model: str = Form(...),
    model_yili: int = Form(...),
    sasi_no: str = Form(...),
    kilometre: int = Form(None),
    firma_adi: str = Form("", max_length=150),
):
    plaka = normalize_plaka(plaka)

    if not plaka or len(plaka) > 20:
        raise HTTPException(status_code=422, detail="Geçerli bir plaka girin.")

    with engine.begin() as connection:
        mevcut_arac_id = plakayi_kontrol_et(connection, plaka)

        if mevcut_arac_id is not None:
            return RedirectResponse(url=f"/arac/{mevcut_arac_id}", status_code=303)
        if musteri_id is None:
            musteri_adi = yeni_musteri_adi.strip()
            if not musteri_adi:
                raise HTTPException(
                    status_code=422,
                    detail="Kayıtlı bir müşteri seçin veya yeni müşterinin adını girin.",
                )

            musteri_id = connection.execute(
                text("""
                    INSERT INTO dbo.MUSTERI (
                        musteri_adi, telefon, kayit_tarihi
                    )
                    OUTPUT INSERTED.musteri_id
                    VALUES (:musteri_adi, :telefon, GETDATE());
                """),
                {
                    "musteri_adi": musteri_adi,
                    "telefon": yeni_musteri_telefon.strip() or None,
                },
            ).scalar_one()
        arac_id = connection.execute(
            text("""
                INSERT INTO dbo.ARAC (
                    musteri_id, plaka, arac_tipi, marka, model,
                    model_yili, sasi_no, kilometre, firma_adi, kaydeden_kullanici_id, kayit_tarihi
                )
                OUTPUT INSERTED.arac_id
                VALUES (
                    :musteri_id, :plaka, :arac_tipi, :marka, :model,
                    :model_yili, :sasi_no, :kilometre, :firma_adi, :kaydeden_kullanici_id, GETDATE()
                );
            """),
            {
                "musteri_id": musteri_id,
                "plaka": plaka,
                "arac_tipi": arac_tipi,
                "marka": marka,
                "model": model,
                "model_yili": model_yili,
                "sasi_no": sasi_no,
                "kilometre": kilometre,
                "firma_adi": firma_adi.strip() or None,
                "kaydeden_kullanici_id": request.session["kullanici_id"],
            },
        ).scalar_one()

    return RedirectResponse(url=f"/arac/{arac_id}", status_code=303)
@app.get("/arac/{arac_id}/duzenle", response_class=HTMLResponse)
def arac_duzenleme_sayfasi(request: Request, arac_id: int):
    with engine.connect() as connection:
        arac = connection.execute(
            text("""
                SELECT arac_id, musteri_id, plaka, firma_adi, arac_tipi,
                       marka, model, model_yili, sasi_no, kilometre
                FROM dbo.ARAC
                WHERE arac_id = :arac_id
            """),
            {"arac_id": arac_id},
        ).mappings().one_or_none()
        if arac is None:
            raise HTTPException(status_code=404, detail="Araç bulunamadı.")
        musteriler = arac_sahibi_secenekleri(connection)
    return templates.TemplateResponse(request, "arac_ekle.html", {"arac": arac, "musteriler": musteriler})


@app.post("/arac/{arac_id}/duzenle", dependencies=[Depends(hesap_form_kontrol)])
def arac_duzenle(
    request: Request,
    arac_id: int,
    musteri_id: int = Form(..., gt=0, le=2147483647),
    plaka: str = Form(..., max_length=20),
    firma_adi: str = Form("", max_length=150),
    arac_tipi: str = Form("", max_length=50),
    marka: str = Form("", max_length=50),
    model: str = Form("", max_length=50),
    model_yili: int | None = Form(None, ge=0, le=2147483647),
    sasi_no: str = Form("", max_length=50),
    kilometre: int | None = Form(None, ge=0, le=2147483647),
):
    plaka = normalize_plaka(plaka)
    arac = {
        "arac_id": arac_id,
        "musteri_id": musteri_id,
        "plaka": plaka,
        "firma_adi": firma_adi.strip() or None,
        "arac_tipi": arac_tipi.strip() or None,
        "marka": marka.strip() or None,
        "model": model.strip() or None,
        "model_yili": model_yili,
        "sasi_no": sasi_no.strip() or None,
        "kilometre": kilometre,
    }
    with engine.begin() as connection:
        cakisan_arac_id = plakayi_kontrol_et(connection, plaka, arac_id)
        kayitli_plaka = connection.execute(
            text("SELECT plaka FROM dbo.ARAC WITH (UPDLOCK) WHERE arac_id = :arac_id"),
            {"arac_id": arac_id},
        ).scalar_one_or_none()
        if kayitli_plaka is None:
            raise HTTPException(status_code=404, detail="Araç bulunamadı.")

        hata = None
        durum_kodu = 422
        ayni_plaka = normalize_plaka(kayitli_plaka) == plaka
        if not plaka or len(plaka.encode("utf-16-le")) > 40:
            hata = "Geçerli bir plaka girin."
        elif cakisan_arac_id is not None and not ayni_plaka:
            hata = "Bu plaka başka bir araç kartına kayıtlı."
            durum_kodu = 409
        elif connection.execute(
            text("SELECT 1 FROM dbo.MUSTERI WHERE musteri_id = :musteri_id"),
            {"musteri_id": musteri_id},
        ).scalar_one_or_none() is None:
            hata = "Listeden kayıtlı bir müşteri seçin."

        if hata:
            musteriler = arac_sahibi_secenekleri(connection)
        else:
            if ayni_plaka:
                arac["plaka"] = kayitli_plaka
            connection.execute(
                text("""
                    UPDATE dbo.ARAC
                    SET musteri_id = :musteri_id, plaka = :plaka, firma_adi = :firma_adi,
                        arac_tipi = :arac_tipi, marka = :marka, model = :model,
                        model_yili = :model_yili, sasi_no = :sasi_no, kilometre = :kilometre
                    WHERE arac_id = :arac_id
                """),
                arac,
            )

    if hata:
        return templates.TemplateResponse(
            request, "arac_ekle.html",
            {"arac": arac, "musteriler": musteriler, "hata": hata}, status_code=durum_kodu,
        )
    return RedirectResponse(url=f"/arac/{arac_id}?guncellendi=1", status_code=303)


@app.get("/servis-ekle")
def servis_ekle_sayfasi(request: Request, arac_id: int | None = None):

    sql = text("""
        SELECT
            a.arac_id,
            a.plaka,
            a.marka,
            a.model,
            m.musteri_adi
        FROM dbo.ARAC AS a
        JOIN dbo.MUSTERI AS m
            ON a.musteri_id = m.musteri_id
        ORDER BY m.musteri_adi, a.plaka;
    """)

    with engine.connect() as connection:
        result = connection.execute(sql)
        araclar = result.mappings().all()

    if arac_id is not None and not any(arac["arac_id"] == arac_id for arac in araclar):
        raise HTTPException(status_code=404, detail="Araç bulunamadı.")

    return templates.TemplateResponse(
        request=request,
        name="servis_ekle.html",
        context={"araclar": araclar, "secili_arac_id": arac_id},
    )


@app.post("/servis-ekle")
def servis_ekle(
    request: Request,
    arac_id: int = Form(...),
    servise_giris_tarihi: str = Form(...),
    ariza_aciklamasi: str = Form(...),
    kilometre: int = Form(None),
    durum: str = Form(...),
    tahmini_tutar: Decimal | None = Form(None),
    servis_notlari: str = Form(""),
    planlanan_isler: str = Form("", max_length=2000),
    finans_alanlari: frozenset[str] = Depends(finans_formu),
):

    sql = text("""
        INSERT INTO dbo.SERVIS
        (
            arac_id,
            servise_giris_tarihi,
            ariza_aciklamasi,
            kilometre,
            durum,
            tahmini_tutar,
            gerceklesen_tutar,
            teslim_tarihi,
            servis_notlari,
            planlanan_isler
        )
        OUTPUT INSERTED.servis_id
        VALUES
        (
            :arac_id,
            :servise_giris_tarihi,
            :ariza_aciklamasi,
            :kilometre,
            :durum,
            :tahmini_tutar,
            NULL,
            NULL,
            :servis_notlari,
            :planlanan_isler
        );
    """)

    with engine.begin() as connection:
        result = connection.execute(
            sql,
            {
                "arac_id": arac_id,
                "servise_giris_tarihi": servise_giris_tarihi,
                "ariza_aciklamasi": ariza_aciklamasi,
                "kilometre": kilometre,
                "durum": durum,
                "tahmini_tutar": tahmini_tutar,
                "servis_notlari": servis_notlari if servis_notlari else None,
                "planlanan_isler": planlanan_isler.strip() or None,
            }
        )

        servis_id = result.scalar_one()

    return templates.TemplateResponse(
        request=request,
        name="servis_ekle.html",
        context={
            "mesaj": "Servis başarıyla oluşturuldu.",
            "yeni_servis_id": servis_id
        }
    )

@app.get("/islem-ekle", response_class=HTMLResponse)
def islem_ekle_sayfasi(
    request: Request,
    servis_id: int | None = None
):

    sql = text("""
        SELECT
            s.servis_id,
            m.musteri_adi,
            a.plaka,
            a.marka,
            a.model,
            s.planlanan_isler, s.ariza_aciklamasi,
            s.durum
        FROM dbo.SERVIS AS s
        JOIN dbo.ARAC AS a
            ON s.arac_id = a.arac_id
        JOIN dbo.MUSTERI AS m
            ON a.musteri_id = m.musteri_id
        ORDER BY s.servis_id DESC;
    """)

    with engine.connect() as connection:
        result = connection.execute(sql)
        servisler = result.mappings().all()
        personeller = connection.execute(
            text("""
                SELECT kullanici_id, ad_soyad
                FROM dbo.KULLANICI
                WHERE aktif = 1 AND rol IN ('calisan', 'patron')
                ORDER BY ad_soyad;
            """)
        ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="islem_ekle.html",
        context={
            "servisler": servisler,
            "secili_servis_id": servis_id,
            "personeller": personeller,
        }
    )
def parca_satirlarini_al(
    sokulen_parca: list[str] = Form(default_factory=list),
    takilan_parca: list[str] = Form(default_factory=list),
    takilan_parca_markasi: list[str] = Form(default_factory=list),
) -> list[dict[str, str | None]]:
    if not len(sokulen_parca) == len(takilan_parca) == len(takilan_parca_markasi):
        raise HTTPException(status_code=422, detail="Parça satırları eksik gönderildi.")

    parcalar = []
    for sokulen, takilan, marka in zip(sokulen_parca, takilan_parca, takilan_parca_markasi):
        sokulen, takilan, marka = sokulen.strip(), takilan.strip(), marka.strip()
        if marka and not takilan:
            raise HTTPException(
                status_code=422,
                detail="Marka girilen satırda takılan parçanın adını da yazın.",
            )
        if not (sokulen or takilan):
            continue
        for deger, sinir in ((sokulen, 150), (takilan, 150), (marka, 100)):
            if len(deger.encode("utf-16-le")) > sinir * 2:
                raise HTTPException(status_code=422, detail="Parça bilgisi çok uzun.")
        parcalar.append({
            "sokulen_parca": sokulen or None,
            "takilan_parca": takilan or None,
            "takilan_parca_markasi": marka or None,
        })
    return parcalar


def islem_parcalarini_ekle(connection, islem_id, parcalar):
    if not parcalar:
        return

    connection.execute(
        text("""
            INSERT INTO dbo.ISLEM_PARCA (
                islem_id, sokulen_parca, takilan_parca, takilan_parca_markasi
            )
            VALUES (
                :islem_id, :sokulen_parca, :takilan_parca, :takilan_parca_markasi
            );
        """),
        [{"islem_id": islem_id, **parca} for parca in parcalar],
    )


def islem_parcalarini_sil(connection, islem_id):
    connection.execute(
        text("DELETE FROM dbo.ISLEM_PARCA WHERE islem_id = :islem_id;"),
        {"islem_id": islem_id},
    )


@app.post("/islem-ekle")
def islem_ekle(
    request: Request,
    servis_id: int = Form(...),
    calisan_id: int = Form(...),
    islem_aciklamasi: str = Form(...),
    durum: str = Form(...),
    baslangic_tarihi: str = Form(...),
    iscilik_ucreti: Decimal | None = Form(None),
    islem_notlari: str = Form(""),
    finans_alanlari: frozenset[str] = Depends(finans_formu),
    parcalar: list[dict[str, str | None]] = Depends(parca_satirlarini_al),
):

    sql = text("""
        INSERT INTO dbo.ISLEM
        (
            servis_id,
            islem_aciklamasi,
            durum,
            calisan_id,
            kaydeden_kullanici_id,
            baslangic_tarihi,
            bitis_tarihi,
            iscilik_ucreti,
            islem_notlari
        )
        OUTPUT INSERTED.islem_id
        VALUES
        (
            :servis_id,
            :islem_aciklamasi,
            :durum,
            :calisan_id,
            :kaydeden_kullanici_id,
            :baslangic_tarihi,
            NULL,
            :iscilik_ucreti,
            :islem_notlari
        );
    """)

    with engine.begin() as connection:
        personel_var = connection.execute(
            text("""
                SELECT kullanici_id
                FROM dbo.KULLANICI
                WHERE kullanici_id = :calisan_id
                  AND aktif = 1
                  AND rol IN ('calisan', 'patron');
            """),
            {"calisan_id": calisan_id},
        ).scalar_one_or_none()

        if personel_var is None:
            raise HTTPException(status_code=422, detail="Aktif bir usta seçin.")

        islem_id = connection.execute(
            sql,
            {
                "servis_id": servis_id,
                "islem_aciklamasi": islem_aciklamasi,
                "durum": durum,
                "calisan_id": calisan_id,
                "kaydeden_kullanici_id": request.session["kullanici_id"],
                "baslangic_tarihi": baslangic_tarihi,
                "iscilik_ucreti": iscilik_ucreti,
                "islem_notlari": islem_notlari or None,
            },
        ).scalar_one()
        islem_parcalarini_ekle(connection, islem_id, parcalar)

    return RedirectResponse(
        url=f"/servis/{servis_id}",
        status_code=303
    )

@app.get("/servis/{servis_id}", response_class=HTMLResponse)
def servis_detay(request: Request, servis_id: int):

    with engine.connect() as connection:

        servis_sql = text("""
            SELECT
                s.servis_id,
                s.servise_giris_tarihi,
                s.ariza_aciklamasi,
                s.planlanan_isler,
                s.kilometre,
                s.durum,
                s.tahmini_tutar,
                s.gerceklesen_tutar,
                s.teslim_tarihi,
                s.servis_notlari,
                a.arac_id,
                a.plaka,
                a.marka,
                a.model,
                m.musteri_id,
                m.musteri_adi
            FROM dbo.SERVIS AS s
            JOIN dbo.ARAC AS a
                ON s.arac_id = a.arac_id
            JOIN dbo.MUSTERI AS m
                ON a.musteri_id = m.musteri_id
            WHERE s.servis_id = :servis_id;
        """)

        servis_result = connection.execute(
            servis_sql,
            {"servis_id": servis_id}
        )

        servis = servis_result.mappings().first()

        if not servis:
            raise HTTPException(
                status_code=404,
                detail="Servis bulunamadı."
            )

        islem_sql = text("""
            SELECT i.islem_id, i.islem_aciklamasi, i.durum,
                   i.baslangic_tarihi, i.bitis_tarihi,
                   i.iscilik_ucreti, i.islem_notlari,
                   usta.ad_soyad AS usta_adi,
                   kaydeden.ad_soyad AS kaydeden_adi
            FROM dbo.ISLEM AS i
            LEFT JOIN dbo.KULLANICI AS usta
                ON usta.kullanici_id = i.calisan_id
            LEFT JOIN dbo.KULLANICI AS kaydeden
                ON kaydeden.kullanici_id = i.kaydeden_kullanici_id
            WHERE i.servis_id = :servis_id
            ORDER BY i.islem_id DESC;
        """)

        islem_result = connection.execute(
            islem_sql,
            {"servis_id": servis_id}
        )

        islemler = islem_result.mappings().all()

        islem_parcalari = {}
        if islemler:
            parcalar = connection.execute(
                text("""
                    SELECT p.islem_id, p.sokulen_parca, p.takilan_parca,
                           p.takilan_parca_markasi
                    FROM dbo.ISLEM_PARCA AS p
                    JOIN dbo.ISLEM AS i ON i.islem_id = p.islem_id
                    WHERE i.servis_id = :servis_id
                    ORDER BY p.islem_parca_id;
                """),
                {"servis_id": servis_id},
            ).mappings()
            for parca in parcalar:
                islem_parcalari.setdefault(parca["islem_id"], []).append(parca)

        odeme_sql = text("""
            SELECT
                odeme_id,
                servis_id,
                odeme_tarihi,
                tutar,
                odeme_yontemi,
                aciklama
            FROM dbo.ODEME
            WHERE servis_id = :servis_id
            ORDER BY odeme_id DESC;
        """)

        odeme_result = connection.execute(
            odeme_sql,
            {"servis_id": servis_id}
        )

        odemeler = odeme_result.mappings().all()
        toplam_odeme_sql = text("""
            SELECT COALESCE(SUM(tutar), 0)
            FROM dbo.ODEME
            WHERE servis_id = :servis_id;
        """)

        toplam_odeme = connection.execute(
            toplam_odeme_sql,
            {"servis_id": servis_id}
        ).scalar()
        mudahaleler = connection.execute(
            text("""
                SELECT mudahale_tarihi, mudahale_yeri,
                       CASE WHEN :finans_yetkisi = 1
                            THEN yol_ucreti ELSE NULL END AS yol_ucreti
                FROM dbo.MUDAHALE
                WHERE servis_id = :servis_id
                ORDER BY mudahale_tarihi, mudahale_id;
            """),
            {
                "servis_id": servis_id,
                "finans_yetkisi": int(request.state.finans_yetkisi),
            },
        ).mappings().all()
    return templates.TemplateResponse(
        request=request,
        name="servis_detay.html",
                        context={
            "servis": gorunur_kayit(request, servis),
            "islemler": [gorunur_kayit(request, i) for i in islemler],
            "islem_parcalari": islem_parcalari,
            "odemeler": odemeler,
            "mudahaleler": mudahaleler,
            "toplam_odeme": toplam_odeme
        }
    )

@app.get("/servis/{servis_id}/duzenle", response_class=HTMLResponse)
def servis_duzenle_sayfasi(request: Request, servis_id: int):

    with engine.connect() as connection:
        sonuc = connection.execute(
            text("""
                SELECT
                    servis_id,
                    servise_giris_tarihi,
                    ariza_aciklamasi,
                    planlanan_isler,
                    kilometre,
                    durum,
                    tahmini_tutar,
                    gerceklesen_tutar,
                    teslim_tarihi,
                    servis_notlari
                FROM dbo.SERVIS
                WHERE servis_id = :servis_id
            """),
            {"servis_id": servis_id}
        )

        servis = sonuc.mappings().first()

    if not servis:
        raise HTTPException(
            status_code=404,
            detail="Servis bulunamadı."
        )

    return templates.TemplateResponse(
        request=request,
        name="servis_duzenle.html",
                context={"servis": gorunur_kayit(request, servis)}
    )

@app.post("/servis/{servis_id}/duzenle")
def servis_duzenle(
    servis_id: int,
    servise_giris_tarihi: str = Form(""),
    ariza_aciklamasi: str = Form(...),
    kilometre: int | None = Form(None),
    durum: str = Form(...),
    tahmini_tutar: Decimal | None = Form(None),
    gerceklesen_tutar: Decimal | None = Form(None),
    teslim_tarihi: str = Form(""),
    servis_notlari: str = Form(""),
    planlanan_isler: str = Form("", max_length=2000),
    finans_alanlari: frozenset[str] = Depends(finans_formu),
):
    with engine.begin() as connection:
        sonuc = connection.execute(
            text("""
                UPDATE dbo.SERVIS
                SET
                    servise_giris_tarihi = :servise_giris_tarihi,
                    ariza_aciklamasi = :ariza_aciklamasi,
                    kilometre = :kilometre,
                    durum = :durum,
                    tahmini_tutar = CASE WHEN :tahmini_gonderildi = 1
                        THEN :tahmini_tutar ELSE tahmini_tutar END,
                    gerceklesen_tutar = CASE WHEN :gerceklesen_gonderildi = 1
                        THEN :gerceklesen_tutar ELSE gerceklesen_tutar END,
                    teslim_tarihi = :teslim_tarihi,
                    servis_notlari = :servis_notlari,
                    planlanan_isler = :planlanan_isler
                WHERE servis_id = :servis_id
            """),
            {
                "servis_id": servis_id,
                "servise_giris_tarihi": servise_giris_tarihi or None,
                "ariza_aciklamasi": ariza_aciklamasi,
                "kilometre": kilometre,
                "durum": durum,
                "tahmini_tutar": tahmini_tutar,
                "gerceklesen_tutar": gerceklesen_tutar,
                "tahmini_gonderildi": int("tahmini_tutar" in finans_alanlari),
                "gerceklesen_gonderildi": int("gerceklesen_tutar" in finans_alanlari),
                "teslim_tarihi": teslim_tarihi or None,
                "servis_notlari": servis_notlari or None,
                "planlanan_isler": planlanan_isler.strip() or None,
            }
        )

        if sonuc.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Servis bulunamadı."
            )

    return RedirectResponse(
        url=f"/servis/{servis_id}",
        status_code=303
    )


@app.get("/arac-ara", response_class=HTMLResponse)
def arac_ara(request: Request, q: str = ""):
    q = q.strip()
    plaka = normalize_plaka(q)

    with engine.connect() as connection:
        araclar = connection.execute(
            text("""
                SELECT
                    a.arac_id, a.plaka, a.arac_tipi, a.marka,
                    a.model, a.model_yili, a.kilometre, a.firma_adi,
                    m.musteri_id, m.musteri_adi,
                    CASE
                        WHEN REPLACE(a.plaka, N' ', N'')
                             COLLATE Latin1_General_100_CI_AS = :plaka
                        THEN 1 ELSE 0
                    END AS tam_plaka_eslesmesi
                FROM dbo.ARAC AS a
                JOIN dbo.MUSTERI AS m ON a.musteri_id = m.musteri_id
                WHERE :arama_bos = 1
                   OR REPLACE(a.plaka, N' ', N'')
                      COLLATE Latin1_General_100_CI_AS = :plaka
                   OR a.marka LIKE :arama
                   OR a.model LIKE :arama
                ORDER BY tam_plaka_eslesmesi DESC, a.arac_id DESC;
            """),
            {"plaka": plaka, "arama_bos": int(not q), "arama": f"%{q}%"},
        ).mappings().all()

    plaka_eslesmeleri = [a for a in araclar if a["tam_plaka_eslesmesi"]]
    if len(plaka_eslesmeleri) == 1:
        arac_id = plaka_eslesmeleri[0]["arac_id"]
        return RedirectResponse(url=f"/arac/{arac_id}", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="arac_ara.html",
        context={"araclar": plaka_eslesmeleri or araclar, "q": q},
    )
@app.get("/islem/{islem_id}/duzenle", response_class=HTMLResponse)
def islem_duzenle_sayfasi(request: Request, islem_id: int):

    sql = text("""
        SELECT
            islem_id,
            servis_id,
            islem_aciklamasi,
            durum,
            baslangic_tarihi,
            bitis_tarihi,
            iscilik_ucreti,
            islem_notlari
        FROM dbo.ISLEM
        WHERE islem_id = :islem_id;
    """)

    with engine.connect() as connection:
        result = connection.execute(
            sql,
            {"islem_id": islem_id}
        )

        islem = result.mappings().first()
        if islem is None:
            raise HTTPException(status_code=404, detail="İşlem bulunamadı.")

        parca_satirlari = connection.execute(
            text("""
                SELECT sokulen_parca, takilan_parca, takilan_parca_markasi
                FROM dbo.ISLEM_PARCA
                WHERE islem_id = :islem_id
                ORDER BY islem_parca_id;
            """),
            {"islem_id": islem_id},
        ).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="islem_duzenle.html",
        context={
            "islem": gorunur_kayit(request, islem),
            "parca_satirlari": parca_satirlari,
        }
    )


@app.post("/islem/{islem_id}/duzenle")
def islem_guncelle(
    islem_id: int,
    islem_aciklamasi: str = Form(...),
    durum: str = Form(...),
    baslangic_tarihi: str = Form(...),
    bitis_tarihi: str = Form(""),
    iscilik_ucreti: Decimal | None = Form(None),
    islem_notlari: str = Form(""),
    parca_formu_gonderildi: bool = Form(False),
    finans_alanlari: frozenset[str] = Depends(finans_formu),
    parcalar: list[dict[str, str | None]] = Depends(parca_satirlarini_al),
):

    sql = text("""
        UPDATE dbo.ISLEM
        SET
            islem_aciklamasi = :islem_aciklamasi,
            durum = :durum,
            baslangic_tarihi = :baslangic_tarihi,
            bitis_tarihi = NULLIF(:bitis_tarihi, ''),
            iscilik_ucreti = CASE WHEN :iscilik_gonderildi = 1
                THEN :iscilik_ucreti ELSE iscilik_ucreti END,
            islem_notlari = :islem_notlari
        OUTPUT INSERTED.servis_id
        WHERE islem_id = :islem_id;
    """)

    with engine.begin() as connection:
        servis_id = connection.execute(
            sql,
            {
                "islem_id": islem_id,
                "islem_aciklamasi": islem_aciklamasi,
                "durum": durum,
                "baslangic_tarihi": baslangic_tarihi,
                "bitis_tarihi": bitis_tarihi,
                "iscilik_ucreti": iscilik_ucreti,
                "iscilik_gonderildi": int("iscilik_ucreti" in finans_alanlari),
                "islem_notlari": islem_notlari,
            },
        ).scalar_one_or_none()

        if servis_id is None:
            raise HTTPException(status_code=404, detail="İşlem bulunamadı.")

        if parca_formu_gonderildi or parcalar:
            islem_parcalarini_sil(connection, islem_id)
            islem_parcalarini_ekle(connection, islem_id, parcalar)

    return RedirectResponse(url=f"/servis/{servis_id}", status_code=303)


@app.post("/islem/{islem_id}/sil")
def islem_sil(islem_id: int, request: Request):
    patron_kontrol(request)

    with engine.begin() as connection:
        servis_id = connection.execute(
            text("""
                SELECT servis_id
                FROM dbo.ISLEM WITH (UPDLOCK, HOLDLOCK)
                WHERE islem_id = :islem_id;
            """),
            {"islem_id": islem_id},
        ).scalar_one_or_none()
        if servis_id is None:
            raise HTTPException(status_code=404, detail="İşlem bulunamadı.")

        islem_parcalarini_sil(connection, islem_id)
        connection.execute(
            text("DELETE FROM dbo.ISLEM WHERE islem_id = :islem_id;"),
            {"islem_id": islem_id},
        )

    return RedirectResponse(url=f"/servis/{servis_id}", status_code=303)


@app.get("/odeme-ekle", response_class=HTMLResponse)
def odeme_ekle_sayfasi(request: Request, servis_id: int | None = None):
    with engine.connect() as connection:
        servisler = connection.execute(
            text("""
                SELECT s.servis_id, a.plaka, s.ariza_aciklamasi
                FROM dbo.SERVIS AS s
                JOIN dbo.ARAC AS a ON a.arac_id = s.arac_id
                WHERE :servis_id IS NULL OR s.servis_id = :servis_id
                ORDER BY s.servis_id DESC
            """),
            {"servis_id": servis_id},
        ).mappings().all()

    if servis_id is not None and not servisler:
        raise HTTPException(status_code=404, detail="Servis bulunamadı.")

    return templates.TemplateResponse(
        request=request,
        name="odeme_ekle.html",
        context={"servis_id": servis_id, "servisler": servisler},
    )


@app.post("/odeme-ekle")
def odeme_ekle(
    servis_id: int = Form(...),
    odeme_tarihi: str = Form(...),
    tutar: float = Form(...),
    odeme_yontemi: str = Form(...),
    aciklama: str = Form("")
):
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO dbo.ODEME
                    (servis_id, odeme_tarihi, tutar, odeme_yontemi, aciklama)
                VALUES
                    (:servis_id, :odeme_tarihi, :tutar, :odeme_yontemi, :aciklama)
            """),
            {
                "servis_id": servis_id,
                "odeme_tarihi": odeme_tarihi,
                "tutar": tutar,
                "odeme_yontemi": odeme_yontemi,
                "aciklama": aciklama or None
            }
        )

    return RedirectResponse(
        url=f"/servis/{servis_id}",
        status_code=303
    )

@app.get("/odeme/{odeme_id}/duzenle", response_class=HTMLResponse)
def odeme_duzenle_sayfasi(request: Request, odeme_id: int):
    with engine.connect() as connection:
        sonuc = connection.execute(
            text("""
                SELECT
                    odeme_id,
                    servis_id,
                    odeme_tarihi,
                    tutar,
                    odeme_yontemi,
                    aciklama
                FROM dbo.ODEME
                WHERE odeme_id = :odeme_id
            """),
            {"odeme_id": odeme_id}
        )
        odeme = sonuc.mappings().first()

    if not odeme:
        raise HTTPException(
            status_code=404,
            detail="Ödeme bulunamadı."
        )

    return templates.TemplateResponse(
        request=request,
        name="odeme_duzenle.html",
        context={"odeme": odeme}
    )


@app.post("/odeme/{odeme_id}/duzenle")
def odeme_duzenle(
    odeme_id: int,
    odeme_tarihi: str = Form(...),
    tutar: float = Form(...),
    odeme_yontemi: str = Form(...),
    aciklama: str = Form("")
):
    with engine.begin() as connection:
        sonuc = connection.execute(
            text("""
                UPDATE dbo.ODEME
                SET
                    odeme_tarihi = :odeme_tarihi,
                    tutar = :tutar,
                    odeme_yontemi = :odeme_yontemi,
                    aciklama = :aciklama
                WHERE odeme_id = :odeme_id
            """),
            {
                "odeme_id": odeme_id,
                "odeme_tarihi": odeme_tarihi,
                "tutar": tutar,
                "odeme_yontemi": odeme_yontemi,
                "aciklama": aciklama or None
            }
        )

        if sonuc.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Ödeme bulunamadı."
            )

        servis_id = connection.execute(
            text("""
                SELECT servis_id
                FROM dbo.ODEME
                WHERE odeme_id = :odeme_id
            """),
            {"odeme_id": odeme_id}
        ).scalar()

    return RedirectResponse(
        url=f"/servis/{servis_id}",
        status_code=303
    )



@app.post("/odeme/{odeme_id}/sil")
def odeme_sil(odeme_id: int, request: Request):
    patron_kontrol(request)

    with engine.begin() as connection:
        servis_id = connection.execute(
            text("""
                SELECT servis_id
                FROM dbo.ODEME
                WHERE odeme_id = :odeme_id
            """),
            {"odeme_id": odeme_id}
        ).scalar()

        if servis_id is None:
            raise HTTPException(
                status_code=404,
                detail="Ödeme bulunamadı."
            )

        connection.execute(
            text("""
                DELETE FROM dbo.ODEME
                WHERE odeme_id = :odeme_id
            """),
            {"odeme_id": odeme_id}
        )

    return RedirectResponse(
        url=f"/servis/{servis_id}",
        status_code=303
    )
@app.post("/servis/{servis_id}/mudahale-ekle", dependencies=[Depends(finans_formu)])
def mudahale_ekle(
    servis_id: int,
    mudahale_tarihi: date = Form(...),
    mudahale_yeri: Literal["dukkan", "yol"] = Form(...),
    yol_ucreti: Decimal | None = Form(None, ge=0, max_digits=10, decimal_places=2),
):
    if mudahale_yeri == "dukkan" and yol_ucreti is not None:
        raise HTTPException(
            status_code=422,
            detail="Yol ücreti yalnızca yol yardım müdahalesine girilebilir.",
        )

    with engine.begin() as connection:
        mudahale_id = connection.execute(
            text("""
                INSERT INTO dbo.MUDAHALE (
                    servis_id, mudahale_tarihi, mudahale_yeri, yol_ucreti
                )
                OUTPUT INSERTED.mudahale_id
                SELECT servis_id, :tarih, :yer, :ucret
                FROM dbo.SERVIS
                WHERE servis_id = :servis_id;
            """),
            {
                "servis_id": servis_id,
                "tarih": mudahale_tarihi,
                "yer": mudahale_yeri,
                "ucret": yol_ucreti,
            },
        ).scalar_one_or_none()

    if mudahale_id is None:
        raise HTTPException(status_code=404, detail="Servis bulunamadı.")

    return RedirectResponse(url=f"/servis/{servis_id}#mudahaleler", status_code=303)




@app.get("/islemler", response_class=HTMLResponse)
def islemleri_listele(request: Request):
    with engine.connect() as connection:
        islemler = connection.execute(
            text("""
                SELECT i.islem_id, i.servis_id, i.islem_aciklamasi, i.durum,
                       i.baslangic_tarihi, i.bitis_tarihi, a.plaka,
                       usta.ad_soyad AS usta_adi, kaydeden.ad_soyad AS kaydeden_adi
                FROM dbo.ISLEM AS i
                JOIN dbo.SERVIS AS s ON s.servis_id = i.servis_id
                JOIN dbo.ARAC AS a ON a.arac_id = s.arac_id
                LEFT JOIN dbo.KULLANICI AS usta ON usta.kullanici_id = i.calisan_id
                LEFT JOIN dbo.KULLANICI AS kaydeden ON kaydeden.kullanici_id = i.kaydeden_kullanici_id
                ORDER BY i.baslangic_tarihi DESC, i.islem_id DESC
            """)
        ).mappings().all()

    return templates.TemplateResponse(request, "islemler.html", {"islemler": islemler})


@app.get("/odemeler", response_class=HTMLResponse)
def odemeleri_listele(request: Request):
    with engine.connect() as connection:
        odemeler = connection.execute(
            text("""
                SELECT o.odeme_id, o.servis_id, o.odeme_tarihi, o.tutar, o.odeme_yontemi,
                       o.aciklama, a.plaka, m.musteri_adi
                FROM dbo.ODEME AS o
                JOIN dbo.SERVIS AS s ON s.servis_id = o.servis_id
                JOIN dbo.ARAC AS a ON a.arac_id = s.arac_id
                JOIN dbo.MUSTERI AS m ON m.musteri_id = a.musteri_id
                ORDER BY o.odeme_tarihi DESC, o.odeme_id DESC
            """)
        ).mappings().all()
    return templates.TemplateResponse(request, "odemeler.html", {"odemeler": odemeler})


@app.get(HESAP_YONETIMI_YOLU, response_class=HTMLResponse, dependencies=[Depends(patron_kontrol)])
def kullanici_yetkileri(request: Request):
    with engine.connect() as connection:
        kullanicilar = connection.execute(
            text("""
                SELECT kullanici_id, kullanici_adi, ad_soyad, rol, aktif, olusturma_tarihi,
                       gecici_sifre_son_tarih
                FROM dbo.KULLANICI
                ORDER BY ad_soyad, kullanici_id
            """)
        ).mappings().all()
    return hesap_sayfasi(request, "kullanici_yetkileri.html", {"kullanicilar": kullanicilar})


@app.get(HESAP_YONETIMI_YOLU + "/yeni", response_class=HTMLResponse, dependencies=[Depends(patron_kontrol)])
def kullanici_ekleme_sayfasi(request: Request):
    return hesap_sayfasi(request, "kullanici_formu.html", {"hesap": {}})


@app.post(
    HESAP_YONETIMI_YOLU + "/yeni",
    response_class=HTMLResponse,
    dependencies=[Depends(patron_kontrol), Depends(hesap_form_kontrol)],
)
def panelden_kullanici_ekle(
    request: Request,
    ad_soyad: str = Form(..., max_length=100),
    kullanici_adi: str = Form(..., max_length=50),
    rol: Literal["calisan", "muhasebe"] = Form(...),
):
    ad_soyad = ad_soyad.strip()
    kullanici_adi = kullanici_adi.strip().lower()
    hesap = {"ad_soyad": ad_soyad, "kullanici_adi": kullanici_adi, "rol": rol}
    if not ad_soyad or not re.fullmatch(r"[a-z0-9._-]{3,50}", kullanici_adi):
        return hesap_sayfasi(
            request, "kullanici_formu.html",
            {"hesap": hesap, "hata": "Ad soyad ve geçerli bir kullanıcı adı girin."}, 400,
        )

    gecici_sifre = token_urlsafe(18)
    with engine.begin() as connection:
        kullanici_id = connection.execute(
            text("""
                INSERT INTO dbo.KULLANICI
                    (kullanici_adi, sifre_hash, ad_soyad, rol, aktif, olusturma_tarihi, gecici_sifre_son_tarih)
                OUTPUT INSERTED.kullanici_id
                SELECT :kullanici_adi, :sifre_hash, :ad_soyad, :rol, 1, SYSUTCDATETIME(),
                       DATEADD(hour, :sure, SYSUTCDATETIME())
                WHERE NOT EXISTS (
                    SELECT 1 FROM dbo.KULLANICI WITH (UPDLOCK, HOLDLOCK)
                    WHERE kullanici_adi = :kullanici_adi
                )
            """),
            {**hesap, "sifre_hash": password_hash.hash(gecici_sifre), "sure": GECICI_SIFRE_SAAT},
        ).scalar_one_or_none()

    if kullanici_id is None:
        return hesap_sayfasi(
            request, "kullanici_formu.html",
            {"hesap": hesap, "hata": "Bu kullanıcı adı zaten kullanılıyor."}, 409,
        )
    return hesap_sayfasi(
        request, "gecici_sifre.html",
        {"kullanici_adi": kullanici_adi, "gecici_sifre": gecici_sifre, "sure": GECICI_SIFRE_SAAT},
        201,
    )


@app.get(
    HESAP_YONETIMI_YOLU + "/{kullanici_id}",
    response_class=HTMLResponse,
    dependencies=[Depends(patron_kontrol)],
)
def kullanici_yetkisi_sayfasi(request: Request, kullanici_id: int):
    with engine.connect() as connection:
        hesap = connection.execute(
            text("""
                SELECT kullanici_id, kullanici_adi, ad_soyad, rol, aktif, oturum_surumu
                FROM dbo.KULLANICI
                WHERE kullanici_id = :kullanici_id AND rol IN ('calisan', 'muhasebe')
            """),
            {"kullanici_id": kullanici_id},
        ).mappings().one_or_none()

    if hesap is None:
        raise HTTPException(status_code=404, detail="Yönetilebilir hesap bulunamadı.")
    return hesap_sayfasi(request, "kullanici_formu.html", {"hesap": hesap})


@app.post(
    HESAP_YONETIMI_YOLU + "/{kullanici_id}",
    dependencies=[Depends(patron_kontrol), Depends(hesap_form_kontrol)],
)
def kullanici_yetkisini_guncelle(
    kullanici_id: int,
    rol: Literal["calisan", "muhasebe"] = Form(...),
    aktif: bool = Form(...),
    oturum_surumu: int = Form(...),
):
    with engine.begin() as connection:
        sonuc = connection.execute(
            text("""
                UPDATE dbo.KULLANICI
                SET rol = :rol, aktif = :aktif,
                    oturum_surumu = oturum_surumu + CASE WHEN rol <> :rol OR aktif <> :aktif THEN 1 ELSE 0 END
                OUTPUT INSERTED.kullanici_id
                WHERE kullanici_id = :kullanici_id AND rol IN ('calisan', 'muhasebe')
                  AND oturum_surumu = :oturum_surumu
            """),
            {"kullanici_id": kullanici_id, "rol": rol, "aktif": aktif, "oturum_surumu": oturum_surumu},
        ).scalar_one_or_none()

    if sonuc is None:
        raise HTTPException(status_code=409, detail="Hesap güncellenemedi. Kullanıcı listesini yenileyin.")
    return RedirectResponse(url=HESAP_YONETIMI_YOLU, status_code=303)


@app.post(
    HESAP_YONETIMI_YOLU + "/{kullanici_id}/gecici-sifre",
    response_class=HTMLResponse,
    dependencies=[Depends(patron_kontrol), Depends(hesap_form_kontrol)],
)
def kullanici_sifresini_sifirla(request: Request, kullanici_id: int, oturum_surumu: int = Form(...)):
    gecici_sifre = token_urlsafe(18)
    with engine.begin() as connection:
        kullanici_adi = connection.execute(
            text("""
                UPDATE dbo.KULLANICI
                SET sifre_hash = :sifre_hash, oturum_surumu = oturum_surumu + 1,
                    gecici_sifre_son_tarih = DATEADD(hour, :sure, SYSUTCDATETIME())
                OUTPUT INSERTED.kullanici_adi
                WHERE kullanici_id = :kullanici_id AND aktif = 1 AND rol IN ('calisan', 'muhasebe')
                  AND oturum_surumu = :oturum_surumu
            """),
            {
                "kullanici_id": kullanici_id, "sifre_hash": password_hash.hash(gecici_sifre),
                "sure": GECICI_SIFRE_SAAT, "oturum_surumu": oturum_surumu,
            },
        ).scalar_one_or_none()

    if kullanici_adi is None:
        raise HTTPException(status_code=409, detail="Geçici şifre oluşturulamadı. Kullanıcı listesini yenileyin.")
    return hesap_sayfasi(
        request, "gecici_sifre.html",
        {"kullanici_adi": kullanici_adi, "gecici_sifre": gecici_sifre, "sure": GECICI_SIFRE_SAAT},
    )
