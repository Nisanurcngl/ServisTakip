import urllib.parse
from sqlalchemy import create_engine, text

connection_string = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=(localdb)\\MSSQLLocalDB;"
    "DATABASE=ServisTakipDB;"
    "Trusted_Connection=Yes;"
    "TrustServerCertificate=Yes;"
)

params = urllib.parse.quote_plus(connection_string)

engine = create_engine(
    f"mssql+pyodbc:///?odbc_connect={params}"
)

with engine.connect() as connection:
    result = connection.execute(text("SELECT DB_NAME()"))
    print("Bağlanılan veritabanı:", result.scalar())