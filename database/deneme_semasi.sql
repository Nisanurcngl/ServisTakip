-- Bu betiği boş deneme veritabanında çalıştırın.
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

CREATE TABLE [dbo].[ARAC](
	[arac_id] [int] IDENTITY(1,1) NOT NULL,
	[musteri_id] [int] NOT NULL,
	[plaka] [nvarchar](20) NOT NULL,
	[arac_tipi] [nvarchar](50) NULL,
	[marka] [nvarchar](50) NULL,
	[model] [nvarchar](50) NULL,
	[model_yili] [int] NULL,
	[sasi_no] [nvarchar](50) NULL,
	[kilometre] [int] NULL,
	[kayit_tarihi] [date] NULL,
PRIMARY KEY CLUSTERED 
(
	[arac_id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO

CREATE TABLE [dbo].[ISLEM](
	[islem_id] [int] IDENTITY(1,1) NOT NULL,
	[servis_id] [int] NOT NULL,
	[islem_aciklamasi] [nvarchar](500) NULL,
	[durum] [nvarchar](50) NULL,
	[calisan_id] [int] NULL,
	[baslangic_tarihi] [date] NULL,
	[bitis_tarihi] [date] NULL,
	[iscilik_ucreti] [decimal](10, 2) NULL,
	[islem_notlari] [nvarchar](1000) NULL,
PRIMARY KEY CLUSTERED 
(
	[islem_id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO

CREATE TABLE [dbo].[KULLANICI](
	[kullanici_id] [int] IDENTITY(1,1) NOT NULL,
	[kullanici_adi] [nvarchar](50) NOT NULL,
	[sifre_hash] [nvarchar](255) NOT NULL,
	[ad_soyad] [nvarchar](100) NOT NULL,
	[rol] [nvarchar](20) NOT NULL,
	[aktif] [bit] NOT NULL,
	[olusturma_tarihi] [datetime2](7) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[kullanici_id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO

CREATE TABLE [dbo].[MUSTERI](
	[musteri_id] [int] IDENTITY(1,1) NOT NULL,
	[musteri_adi] [nvarchar](100) NOT NULL,
	[telefon] [nvarchar](20) NULL,
	[eposta] [nvarchar](100) NULL,
	[adres] [nvarchar](250) NULL,
	[vergi_no] [nvarchar](20) NULL,
	[musteri_tipi] [nvarchar](50) NULL,
	[kayit_tarihi] [date] NULL,
PRIMARY KEY CLUSTERED 
(
	[musteri_id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO

CREATE TABLE [dbo].[ODEME](
	[odeme_id] [int] IDENTITY(1,1) NOT NULL,
	[servis_id] [int] NOT NULL,
	[odeme_tarihi] [date] NOT NULL,
	[tutar] [decimal](10, 2) NOT NULL,
	[odeme_yontemi] [nvarchar](50) NOT NULL,
	[aciklama] [nvarchar](500) NULL,
PRIMARY KEY CLUSTERED 
(
	[odeme_id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO

CREATE TABLE [dbo].[SERVIS](
	[servis_id] [int] IDENTITY(1,1) NOT NULL,
	[arac_id] [int] NOT NULL,
	[servise_giris_tarihi] [date] NOT NULL,
	[ariza_aciklamasi] [nvarchar](500) NULL,
	[kilometre] [int] NULL,
	[durum] [nvarchar](50) NULL,
	[tahmini_tutar] [decimal](10, 2) NULL,
	[gerceklesen_tutar] [decimal](10, 2) NULL,
	[teslim_tarihi] [date] NULL,
	[servis_notlari] [nvarchar](1000) NULL,
PRIMARY KEY CLUSTERED 
(
	[servis_id] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO

ALTER TABLE [dbo].[KULLANICI] ADD UNIQUE NONCLUSTERED 
(
	[kullanici_adi] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, SORT_IN_TEMPDB = OFF, IGNORE_DUP_KEY = OFF, ONLINE = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
GO

ALTER TABLE [dbo].[KULLANICI] ADD  DEFAULT ((1)) FOR [aktif]
GO

ALTER TABLE [dbo].[KULLANICI] ADD  DEFAULT (sysdatetime()) FOR [olusturma_tarihi]
GO

ALTER TABLE [dbo].[ARAC]  WITH CHECK ADD FOREIGN KEY([musteri_id])
REFERENCES [dbo].[MUSTERI] ([musteri_id])
GO

ALTER TABLE [dbo].[ISLEM]  WITH CHECK ADD FOREIGN KEY([servis_id])
REFERENCES [dbo].[SERVIS] ([servis_id])
GO

ALTER TABLE [dbo].[ODEME]  WITH CHECK ADD  CONSTRAINT [FK_ODEME_SERVIS] FOREIGN KEY([servis_id])
REFERENCES [dbo].[SERVIS] ([servis_id])
GO

ALTER TABLE [dbo].[ODEME] CHECK CONSTRAINT [FK_ODEME_SERVIS]
GO

ALTER TABLE [dbo].[SERVIS]  WITH CHECK ADD FOREIGN KEY([arac_id])
REFERENCES [dbo].[ARAC] ([arac_id])
GO

ALTER TABLE [dbo].[KULLANICI]  WITH CHECK ADD  CONSTRAINT [CK_KULLANICI_ROL] CHECK  (([rol]='calisan' OR [rol]='patron'))
GO

ALTER TABLE [dbo].[KULLANICI] CHECK CONSTRAINT [CK_KULLANICI_ROL]
GO

ALTER TABLE dbo.KULLANICI DROP CONSTRAINT CK_KULLANICI_ROL;
ALTER TABLE dbo.KULLANICI ADD CONSTRAINT CK_KULLANICI_ROL
    CHECK (rol IN (N'patron', N'muhasebe', N'calisan'));

ALTER TABLE dbo.ARAC ADD firma_adi nvarchar(150) NULL,
    kaydeden_kullanici_id int NULL REFERENCES dbo.KULLANICI(kullanici_id);
ALTER TABLE dbo.SERVIS ADD planlanan_isler nvarchar(2000) NULL;

CREATE TABLE dbo.MUDAHALE (
    mudahale_id int IDENTITY(1,1) PRIMARY KEY,
    servis_id int NOT NULL REFERENCES dbo.SERVIS(servis_id),
    mudahale_tarihi date NOT NULL,
    mudahale_yeri varchar(10) NOT NULL,
    yol_ucreti decimal(10,2) NULL,
    CONSTRAINT UQ_MUDAHALE_SERVIS UNIQUE (servis_id, mudahale_id),
    CONSTRAINT CK_MUDAHALE_YER CHECK (mudahale_yeri IN ('dukkan', 'yol')),
    CONSTRAINT CK_MUDAHALE_YOL_UCRETI
        CHECK (yol_ucreti IS NULL OR (mudahale_yeri = 'yol' AND yol_ucreti >= 0))
);

ALTER TABLE dbo.ISLEM ADD mudahale_id int NULL,
    kaydeden_kullanici_id int NULL REFERENCES dbo.KULLANICI(kullanici_id);
GO

ALTER TABLE dbo.ISLEM ADD CONSTRAINT FK_ISLEM_MUDAHALE
    FOREIGN KEY (servis_id, mudahale_id)
    REFERENCES dbo.MUDAHALE (servis_id, mudahale_id);

CREATE TABLE dbo.ISLEM_PARCA (
    islem_parca_id int IDENTITY(1,1) PRIMARY KEY,
    islem_id int NOT NULL REFERENCES dbo.ISLEM(islem_id),
    sokulen_parca nvarchar(150) NULL,
    takilan_parca nvarchar(150) NULL,
    takilan_parca_markasi nvarchar(100) NULL,
    CONSTRAINT CK_ISLEM_PARCA_BILGI CHECK (sokulen_parca IS NOT NULL OR takilan_parca IS NOT NULL)
);
GO
