from fastapi import FastAPI, Form, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from pwdlib import PasswordHash
from database import engine

password_hash = PasswordHash.recommended()

app = FastAPI()

@app.middleware("http")
async def giris_kontrol(request: Request, call_next):
    yol = request.url.path

    izinli_yollar = {"/giris", "/cikis"}

    if (
        yol in izinli_yollar
        or yol == "/static"
        or yol.startswith("/static/")
    ):
        return await call_next(request)

    if not request.session.get("kullanici_id"):
        return RedirectResponse(
            url="/giris",
            status_code=303
        )

    return await call_next(request)

app.add_middleware(
    SessionMiddleware,
    secret_key="fc835140286b76a3bd0e5b94ef0bd923f435d643c7105b3ceb5e97dd29fcc46a",
    same_site="lax",
    https_only=False
)



app.mount(
    "/static",
    StaticFiles(directory=r"C:\Users\nisa.cingilli\ServisTakip\static"),
    name="static"
)

templates = Jinja2Templates(directory="templates")



@app.get("/", response_class=HTMLResponse)
def ana_sayfa(request: Request):
    kullanici_id = request.session.get("kullanici_id")

    with engine.connect() as connection:
        kullanici = connection.execute(
            text("""
                SELECT ad_soyad, rol
                FROM dbo.KULLANICI
                WHERE kullanici_id = :kullanici_id
            """),
            {"kullanici_id": kullanici_id}
        ).mappings().first()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "kullanici": kullanici
        }
    )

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
async def giris_yap(
    request: Request,
    kullanici_adi: str = Form(...),
    sifre: str = Form(...)
):
    with engine.connect() as connection:
        kullanici = connection.execute(
            text("""
                SELECT kullanici_id, kullanici_adi, sifre_hash,
                       ad_soyad, rol, aktif
                FROM dbo.KULLANICI
                WHERE kullanici_adi = :kullanici_adi
            """),
            {"kullanici_adi": kullanici_adi.strip()}
        ).mappings().first()

    if (
        not kullanici
        or not kullanici["aktif"]
        or not password_hash.verify(sifre, kullanici["sifre_hash"])
    ):
        return templates.TemplateResponse(
            request=request,
            name="giris.html",
            context={"hata": "Kullanıcı adı veya şifre hatalı."},
            status_code=401
        )


    request.session.clear()
    request.session["kullanici_id"] = kullanici["kullanici_id"]
    request.session["rol"] = kullanici["rol"]
    return RedirectResponse(url="/", status_code=303)

@app.get("/cikis")
async def cikis_yap(request: Request):
    request.session.clear()
    return RedirectResponse(url="/giris", status_code=303)

def patron_kontrol(request: Request):
    if request.session.get("rol") != "patron":
        raise HTTPException(
            status_code=403,
            detail="Bu işlem için patron yetkisi gerekiyor."
        )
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
                a.arac_tipi,
                a.marka,
                a.model,
                a.model_yili,
                a.sasi_no,
                a.kilometre,
                a.kayit_tarihi,
                m.musteri_id,
                m.musteri_adi
            FROM dbo.ARAC AS a
            JOIN dbo.MUSTERI AS m
                ON a.musteri_id = m.musteri_id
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
            "servisler": servisler
        }
    )

@app.get("/musteriler")
def musterileri_listele(request: Request):

    sql = text("""
        SELECT
            musteri_id,
            musteri_adi,
            telefon,
            eposta,
            adres,
            vergi_no,
            musteri_tipi,
            kayit_tarihi
        FROM dbo.MUSTERI
        ORDER BY musteri_id DESC;
    """)

    with engine.connect() as connection:
        result = connection.execute(sql)
        musteriler = result.mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="musteriler.html",
        context={
            "musteriler": musteriler
        }
    )
@app.get("/musteri/{musteri_id}", response_class=HTMLResponse)
def musteri_detay(request: Request, musteri_id: int):

    with engine.connect() as connection:

        musteri_sql = text("""
            SELECT
                musteri_id,
                musteri_adi,
                telefon,
                eposta,
                adres,
                vergi_no,
                musteri_tipi,
                kayit_tarihi
            FROM dbo.MUSTERI
            WHERE musteri_id = :musteri_id;
        """)

        musteri_result = connection.execute(
            musteri_sql,
            {"musteri_id": musteri_id}
        )

        musteri = musteri_result.mappings().first()

        if not musteri:
            raise HTTPException(
                status_code=404,
                detail="Müşteri bulunamadı."
            )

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
            "araclar": araclar
        }
    )

@app.post("/musteriler")
def musteri_ekle(
    request: Request,
    musteri_adi: str = Form(...),
    telefon: str = Form(...),
    eposta: str = Form(...),
    adres: str = Form(...),
    vergi_no: str = Form(...),
    musteri_tipi: str = Form(...)
):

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
                "telefon": telefon,
                "eposta": eposta,
                "adres": adres,
                "vergi_no": vergi_no,
                "musteri_tipi": musteri_tipi,
            }
        )

        musteri_id = result.scalar_one()

    return templates.TemplateResponse(
    request=request,
    name="musteri_ekle.html",
    context={
        "mesaj": f"Müşteri başarıyla eklendi. Müşteri ID: {musteri_id}"
    }
)
@app.get("/arac-ekle")
def arac_ekle_sayfasi(request: Request):

    sql = text("""
        SELECT musteri_id, musteri_adi
        FROM dbo.MUSTERI
        ORDER BY musteri_adi;
    """)

    with engine.connect() as connection:
        result = connection.execute(sql)
        musteriler = result.mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="arac_ekle.html",
        context={
            "musteriler": musteriler
        }
    )
@app.post("/arac-ekle")
def arac_ekle(
    request: Request,
    musteri_id: int = Form(...),
    plaka: str = Form(...),
    arac_tipi: str = Form(...),
    marka: str = Form(...),
    model: str = Form(...),
    model_yili: int = Form(...),
    sasi_no: str = Form(...),
    kilometre: int = Form(...)
):

    sql = text("""
        INSERT INTO dbo.ARAC
        (
            musteri_id,
            plaka,
            arac_tipi,
            marka,
            model,
            model_yili,
            sasi_no,
            kilometre,
            kayit_tarihi
        )
        OUTPUT INSERTED.arac_id
        VALUES
        (
            :musteri_id,
            :plaka,
            :arac_tipi,
            :marka,
            :model,
            :model_yili,
            :sasi_no,
            :kilometre,
            GETDATE()
        );
    """)

    with engine.begin() as connection:
        result = connection.execute(
            sql,
            {
                "musteri_id": musteri_id,
                "plaka": plaka,
                "arac_tipi": arac_tipi,
                "marka": marka,
                "model": model,
                "model_yili": model_yili,
                "sasi_no": sasi_no,
                "kilometre": kilometre,
            }
        )

        arac_id = result.scalar_one()

    return templates.TemplateResponse(
        request=request,
        name="arac_ekle.html",
        context={
            "mesaj": f"Araç başarıyla eklendi. Araç ID: {arac_id}",
            "musteriler": []
        }
    )
@app.get("/servis-ekle")
def servis_ekle_sayfasi(request: Request):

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

    return templates.TemplateResponse(
        request=request,
        name="servis_ekle.html",
        context={
            "araclar": araclar
        }
    )


@app.post("/servis-ekle")
def servis_ekle(
    request: Request,
    arac_id: int = Form(...),
    servise_giris_tarihi: str = Form(...),
    ariza_aciklamasi: str = Form(...),
    kilometre: int = Form(...),
    durum: str = Form(...),
    tahmini_tutar: float = Form(...),
    servis_notlari: str = Form("")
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
            servis_notlari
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
            :servis_notlari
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
            }
        )

        servis_id = result.scalar_one()

    return templates.TemplateResponse(
        request=request,
        name="servis_ekle.html",
        context={
            "mesaj": f"Servis başarıyla oluşturuldu. Servis ID: {servis_id}",
            "araclar": []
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
            s.ariza_aciklamasi,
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

    return templates.TemplateResponse(
        request=request,
        name="islem_ekle.html",
        context={
            "servisler": servisler,
            "secili_servis_id": servis_id
        }
    )
@app.post("/islem-ekle")
def islem_ekle(
    request: Request,
    servis_id: int = Form(...),
    islem_aciklamasi: str = Form(...),
    durum: str = Form(...),
    baslangic_tarihi: str = Form(...),
    iscilik_ucreti: float = Form(...),
    islem_notlari: str = Form("")
):

    sql = text("""
        INSERT INTO dbo.ISLEM
        (
            servis_id,
            islem_aciklamasi,
            durum,
            calisan_id,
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
            NULL,
            :baslangic_tarihi,
            NULL,
            :iscilik_ucreti,
            :islem_notlari
        );
    """)

    with engine.begin() as connection:
        result = connection.execute(
            sql,
            {
                "servis_id": servis_id,
                "islem_aciklamasi": islem_aciklamasi,
                "durum": durum,
                "baslangic_tarihi": baslangic_tarihi,
                "iscilik_ucreti": iscilik_ucreti,
                "islem_notlari": islem_notlari if islem_notlari else None,
            }
        )

        islem_id = result.scalar_one()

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
            SELECT
                islem_id,
                islem_aciklamasi,
                durum,
                baslangic_tarihi,
                bitis_tarihi,
                iscilik_ucreti,
                islem_notlari
            FROM dbo.ISLEM
            WHERE servis_id = :servis_id
            ORDER BY islem_id DESC;
        """)

        islem_result = connection.execute(
            islem_sql,
            {"servis_id": servis_id}
        )

        islemler = islem_result.mappings().all()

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

    return templates.TemplateResponse(
        request=request,
        name="servis_detay.html",
                context={
            "servis": servis,
            "islemler": islemler,
            "odemeler": odemeler,
            "toplam_odeme":toplam_odeme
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
        context={"servis": servis}
    )

@app.post("/servis/{servis_id}/duzenle")
def servis_duzenle(
    servis_id: int,
    servise_giris_tarihi: str = Form(""),
    ariza_aciklamasi: str = Form(...),
    kilometre: int | None = Form(None),
    durum: str = Form(...),
    tahmini_tutar: float | None = Form(None),
    gerceklesen_tutar: float | None = Form(None),
    teslim_tarihi: str = Form(""),
    servis_notlari: str = Form("")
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
                    tahmini_tutar = :tahmini_tutar,
                    gerceklesen_tutar = :gerceklesen_tutar,
                    teslim_tarihi = :teslim_tarihi,
                    servis_notlari = :servis_notlari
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
                "teslim_tarihi": teslim_tarihi or None,
                "servis_notlari": servis_notlari or None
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


@app.get("/musteri-ara", response_class=HTMLResponse)
def musteri_ara(request: Request, q: str = ""):

    sql = text("""
        SELECT
            musteri_id,
            musteri_adi,
            telefon,
            eposta,
            musteri_tipi
        FROM dbo.MUSTERI
        WHERE musteri_adi LIKE :arama
           OR telefon LIKE :arama
        ORDER BY musteri_adi;
    """)

    with engine.connect() as connection:
        result = connection.execute(
            sql,
            {"arama": f"%{q}%"}
        )

        musteriler = result.mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="musteri_ara.html",
        context={
            "musteriler": musteriler,
            "q": q
        }
    )
@app.get("/arac-ara", response_class=HTMLResponse)
def arac_ara(request: Request, q: str = ""):

    sql = text("""
        SELECT
            a.arac_id,
            a.plaka,
            a.arac_tipi,
            a.marka,
            a.model,
            a.model_yili,
            a.kilometre,
            m.musteri_id,
            m.musteri_adi
        FROM dbo.ARAC AS a
        JOIN dbo.MUSTERI AS m
            ON a.musteri_id = m.musteri_id
        WHERE a.plaka LIKE :arama
           OR a.marka LIKE :arama
           OR a.model LIKE :arama
        ORDER BY a.arac_id DESC;
    """)

    with engine.connect() as connection:
        result = connection.execute(
            sql,
            {"arama": f"%{q}%"}
        )

        araclar = result.mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="arac_ara.html",
        context={
            "araclar": araclar,
            "q": q
        }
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

    if not islem:
        raise HTTPException(
            status_code=404,
            detail="İşlem bulunamadı."
        )

    return templates.TemplateResponse(
        request=request,
        name="islem_duzenle.html",
        context={
            "islem": islem
        }
    )


@app.post("/islem/{islem_id}/duzenle")
def islem_guncelle(
    islem_id: int,
    islem_aciklamasi: str = Form(...),
    durum: str = Form(...),
    baslangic_tarihi: str = Form(...),
    bitis_tarihi: str = Form(""),
    iscilik_ucreti: float = Form(...),
    islem_notlari: str = Form("")
):

    sql = text("""
        UPDATE dbo.ISLEM
        SET
            islem_aciklamasi = :islem_aciklamasi,
            durum = :durum,
            baslangic_tarihi = :baslangic_tarihi,
            bitis_tarihi = NULLIF(:bitis_tarihi, ''),
            iscilik_ucreti = :iscilik_ucreti,
            islem_notlari = :islem_notlari
        WHERE islem_id = :islem_id;
    """)

    with engine.begin() as connection:
        connection.execute(
            sql,
            {
                "islem_id": islem_id,
                "islem_aciklamasi": islem_aciklamasi,
                "durum": durum,
                "baslangic_tarihi": baslangic_tarihi,
                "bitis_tarihi": bitis_tarihi,
                "iscilik_ucreti": iscilik_ucreti,
                "islem_notlari": islem_notlari
            }
        )

    return RedirectResponse(
        url="/servis/2",
        status_code=303
    )


@app.post("/islem/{islem_id}/sil")
def islem_sil(islem_id: int, request: Request):
    patron_kontrol(request)

    sql = text("""
        DELETE FROM dbo.ISLEM
        WHERE islem_id = :islem_id;
    """)

    with engine.begin() as connection:
        connection.execute(
            sql,
            {"islem_id": islem_id}
        )

    return RedirectResponse(
        url="/servis/2",
        status_code=303
    )



@app.get("/odeme-ekle", response_class=HTMLResponse)
def odeme_ekle_sayfasi(request: Request, servis_id: int):
    with engine.connect() as connection:
        servis_sql = text("""
            SELECT servis_id
            FROM dbo.SERVIS
            WHERE servis_id = :servis_id
        """)
        servis = connection.execute(
            servis_sql, {"servis_id": servis_id}
        ).first()

    if not servis:
        raise HTTPException(status_code=404, detail="Servis bulunamadı.")

    return templates.TemplateResponse(
        request=request,
        name="odeme_ekle.html",
        context={"servis_id": servis_id}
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


