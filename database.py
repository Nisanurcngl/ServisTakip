import os
import urllib.parse

from sqlalchemy import create_engine, text

connection_string = os.getenv("SERVISTAKIP_ODBC_CONNECTION_STRING")
if not connection_string:
    if os.name != "nt":
        raise RuntimeError("SERVISTAKIP_ODBC_CONNECTION_STRING ayarlanmalı.")
    server = os.getenv("SERVISTAKIP_DB_SERVER", "localhost")
    connection_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={server};"
        "DATABASE=ServisTakipDB;"
        "Trusted_Connection=Yes;"
        "TrustServerCertificate=Yes;"
    )

params = urllib.parse.quote_plus(connection_string)

engine = create_engine(
    f"mssql+pyodbc:///?odbc_connect={params}",
    pool_pre_ping=True,
)

if __name__ == "__main__":
    with engine.connect() as connection:
        result = connection.execute(text("SELECT DB_NAME()"))
        print("Bağlanılan veritabanı:", result.scalar())
