-- SSMS'te ServisTakip'in bağlandığı veritabanını seçerek çalıştırın.
SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;

    IF COL_LENGTH(N'dbo.KULLANICI', N'oturum_surumu') IS NULL
        ALTER TABLE dbo.KULLANICI
            ADD oturum_surumu int NOT NULL CONSTRAINT DF_KULLANICI_oturum_surumu DEFAULT (0);

    IF COL_LENGTH(N'dbo.KULLANICI', N'gecici_sifre_son_tarih') IS NULL
        ALTER TABLE dbo.KULLANICI ADD gecici_sifre_son_tarih datetime2(7) NULL;

    IF OBJECT_ID(N'dbo.CK_KULLANICI_ROL', N'C') IS NOT NULL
        ALTER TABLE dbo.KULLANICI DROP CONSTRAINT CK_KULLANICI_ROL;

    ALTER TABLE dbo.KULLANICI WITH CHECK ADD CONSTRAINT CK_KULLANICI_ROL
        CHECK (rol IN (N'patron', N'muhasebe', N'calisan'));

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
