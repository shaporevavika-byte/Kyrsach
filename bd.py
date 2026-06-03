import psycopg2
import pandas as pd

DB_NAME = "airquality_db_new"
USER = "postgres"
PASSWORD = "postgres"
HOST = "localhost"
PORT = "5432"

conn = psycopg2.connect(
    database="postgres",
    user=USER,
    password=PASSWORD,
    host=HOST,
    port=PORT
)
conn.autocommit = True
cursor = conn.cursor()

cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
exists = cursor.fetchone()
if not exists:
    cursor.execute(f"CREATE DATABASE {DB_NAME}")

cursor.close()
conn.close()

conn = psycopg2.connect(
    database=DB_NAME,
    user=USER,
    password=PASSWORD,
    host=HOST,
    port=PORT
)
cursor = conn.cursor()

create_measurements_table = """
CREATE TABLE IF NOT EXISTS measurements (
    DATE DATE PRIMARY KEY NOT NULL,
    AQI INTEGER CHECK (AQI > 0),
    PM25 INTEGER,
    PM10 INTEGER,
    NO2 INTEGER,
    O3 INTEGER,
    SO2 INTEGER,
    CO INTEGER
);
"""
cursor.execute(create_measurements_table)

create_districts_table = """
CREATE TABLE IF NOT EXISTS districts (
    ID SERIAL PRIMARY KEY NOT NULL,
    DATE DATE NOT NULL,
    NAME VARCHAR(50) NOT NULL CHECK (NAME IN ('Центральный', 'Ленинский', 'Октябрьский', 'Кировский', 'Советский', 'Калининский', 'Дзержинский', 'Заельцовский')),
    COORDINATES NUMERIC(5,2) NOT NULL,
    AQI INTEGER CHECK (AQI > 0)
);
"""
cursor.execute(create_districts_table)

conn.commit()
cursor.close()
conn.close()

conn = psycopg2.connect(
    database=DB_NAME,
    user=USER,
    password=PASSWORD,
    host=HOST,
    port=PORT
)
cursor = conn.cursor()

df = pd.read_csv('air_quality_novosibirsk_2026.csv', parse_dates=['Date'])
df.columns = ['DATE', 'AQI', 'Category', 'PM25', 'PM10', 'NO2', 'O3', 'SO2', 'CO']
df = df.dropna()

count_meas = 0
for _, row in df.iterrows():
    cursor.execute("""
        INSERT INTO measurements (DATE, AQI, PM25, PM10, NO2, O3, SO2, CO)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (DATE) DO NOTHING;
    """, (
        row['DATE'].date(),
        int(row['AQI']),
        int(row['PM25']),
        int(row['PM10']),
        int(row['NO2']),
        int(row['O3']),
        int(row['SO2']),
        int(row['CO'])
    ))
    count_meas += 1

conn.commit()
print(f"Загружено записей в таблицу 'measurements': {count_meas}")

cursor.close()
conn.close()

conn = psycopg2.connect(
    database=DB_NAME,
    user=USER,
    password=PASSWORD,
    host=HOST,
    port=PORT
)
cursor = conn.cursor()

cursor.execute("SELECT MAX(DATE) FROM measurements")
last_date = cursor.fetchone()[0]

districts_data = [
    (last_date, 'Центральный', 55.03, 34),
    (last_date, 'Ленинский', 54.99, 36),
    (last_date, 'Октябрьский', 55.05, 32),
    (last_date, 'Кировский', 55.01, 35),
    (last_date, 'Советский', 54.98, 30),
    (last_date, 'Калининский', 55.07, 37),
    (last_date, 'Дзержинский', 55.06, 33),
    (last_date, 'Заельцовский', 55.08, 31),
]

count_dist = 0
for district in districts_data:
    cursor.execute("""
        INSERT INTO districts (DATE, NAME, COORDINATES, AQI)
        VALUES (%s, %s, %s, %s)
    """, district)
    count_dist += 1

conn.commit()
print(f"Загружено записей в таблицу 'districts': {count_dist}")

cursor.close()
conn.close()

print("База данных успешно создана и заполнена")