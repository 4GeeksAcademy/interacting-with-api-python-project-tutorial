##Paso 1: Preparar entorno

import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sqlalchemy

url = "https://api.worldbank.org/v2"

response = requests.get(url)

## Paso 2: Explorar la API

# Paso 2.1: Obtener metadatos de países

url_country = "https://api.worldbank.org/v2/country"
params_country = {
    "format": "json",
    "per_page": 5,
    "page": 1,
}

response_country = requests.get(url_country, params=params_country, timeout=30)
response_country.raise_for_status()
payload_country = response_country.json()

print("Metadatos:", payload_country[0])
print("Primer elemento:", payload_country[1][0])

## Paso 2.2: Obtener metadatos de indicadores

url_indicator = "https://api.worldbank.org/v2/indicator"
params_indicator = {
    "format": "json",
    "per_page": 5,
    "page": 1,
}

response_indicator = requests.get(url_indicator, params=params_indicator, timeout=30)
response_indicator.raise_for_status()
payload_indicator = response_indicator.json()

print("Metadatos:", payload_indicator[0])
print("Primer indicador:", payload_indicator[1][0])

""" Siguiente paso

Elige 5 países e indicadores que te interesen, por ejemplo:
- Países: MEX, ESP, BRA, ARG, VEN
- Indicadores: SP.POP.TOTL, NY.GDP.PCAP.CD, EN.ATM.CO2E.PC, SP.DYN.LE00.IN """

countries = ["MEX", "ESP", "BRA", "ARG", "VEN"]
indicators = ["SP.POP.TOTL", "NY.GDP.PCAP.CD", "EN.ATM.CO2E.PC", "SP.DYN.LE00.IN"]

print("Países seleccionados:", countries)
print("Indicadores seleccionados:", indicators)

""" Paso 3: Descargar datos

Descarga series temporales 2010-2024 para los paises e indicadores que elegiste.

Objetivo:

- Consumir la API para varios paises e indicadores
- Manejar paginacion cuando aplique
- Guardar respuestas en una estructura temporal (lista de diccionarios) """

import requests
import pandas as pd
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://api.worldbank.org/v2"
TIMEOUT = 60 #tiempo de espera en segundos para las solicitudes HTTP

session = requests.Session() # Crear una sesión para reutilizar conexiones

#se crea un retry para manejar reintentos en caso de errores de conexión o respuestas no exitosas
retry = Retry(
    total=5,
    connect=5,
    read=5,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
)
session.mount("https://", HTTPAdapter(max_retries=retry))
session.mount("http://", HTTPAdapter(max_retries=retry))


def fetch_indicator_data(country_code, indicator_id, start_year=2010, end_year=2024, max_retries=3): #funcion para obtener datos de un indicador específico para un país en un rango de años
    endpoint = f"{BASE_URL}/country/{country_code}/indicator/{indicator_id}" #URL para un indicador específico de un país
    page = 1
    all_rows = []

    while True:
        # Parámetros de la solicitud (devuelve formato JSON, rango de años, número de resultados por página y página actual)
        params = {
            "format": "json",
            "date": f"{start_year}:{end_year}",
            "per_page": 50,
            "page": page,
        }

        last_error = None
        payload = None

        for attempt in range(max_retries):
            try:
                response = session.get(endpoint, params=params, timeout=TIMEOUT)
                response.raise_for_status()
                payload = response.json()
                break
            except requests.exceptions.RequestException as exc:
                last_error = exc
                if attempt < max_retries - 1:
                    time.sleep(0.5 * (attempt + 1))

        if payload is None:
            print(f"No se pudo obtener datos para {country_code}/{indicator_id}: {last_error}")
            return all_rows

        if not isinstance(payload, list) or len(payload) < 2:
            break
        
        # Se extraen los metadatos y las filas de datos del payload
        metadata = payload[0] #metadatos de la respuesta, que incluyen información sobre la paginación y el total de resultados
        rows = payload[1] or [] #filas de datos de la respuesta
        all_rows.extend(rows)

        #paginación: se verifica si se han obtenido todas las páginas de resultados. Si la página actual es mayor o igual al total de páginas, se rompe el bucle
        total_pages = int(metadata.get("pages", 1))
        if page >= total_pages:
            break
        page += 1

    return all_rows


countries = ["MEX", "ESP", "BRA", "ARG", "VEN"]
indicators = ["SP.POP.TOTL", "NY.GDP.PCAP.CD", "EN.ATM.CO2E.PC", "SP.DYN.LE00.IN"]

records = []

for country in countries:
    for indicator in indicators:
        rows = fetch_indicator_data(country, indicator)
        for row in rows:
            records.append({
                "country": row.get("country", {}).get("value", country),
                "indicator": indicator,
                "year": row.get("date"),
                "value": row.get("value"),
            })

print(records)

""" Paso 4: Transformar respuesta a DataFrames

Crea una tabla (DataFrame) por indicador para facilitar comparaciones entre países.

Columnas sugeridas por tabla:
- country
- year
- value

Limpieza mínima:
- Eliminar filas con value nulo cuando sea necesario
- Convertir year a entero
- Convertir value a numérico """

df = pd.DataFrame(records)
print(f"Registros descargados: {len(df)}")


#Eliminar filas con value nulos
df_clean = df.dropna(subset=["value"])
print(f"Registros sin valores nulos: {len(df_clean)}")

#Convertir la columna 'year' a tipo entero
df_clean["year"] = df_clean["year"].astype(int)

#Convertir la columna 'value' a tipo float
df_clean["value"] = df_clean["value"].astype(float)

df_clean.head(10)

""" Paso 5: Analisis y visualizaciones

Genera al menos 2 graficos y explica hallazgos en celdas Markdown.

Ejemplos:

1. Line chart: evolucion de un indicador por pais (2010-2024)
2. Scatter plot: relacion entre dos indicadores para un anio reciente """

#Grafico de evolución de la población total (SP.POP.TOTL) para los países seleccionados
plt.figure(figsize=(12, 6))
sns.lineplot(data=df_clean[df_clean["indicator"] == "SP.POP.TOTL"], x="year", y="value", hue="country", marker="o")
plt.title("Evolución de la población total (SP.POP.TOTL) por país")
plt.xlabel("Año")
plt.ylabel("Población total")

#Grafico scatter de la relación entre PIB per cápita (NY.GDP.PCAP.CD) y emisiones CO2 (EN.ATM.CO2E.PC) para los países seleccionados
plt.figure(figsize=(12, 6))
sns.scatterplot(
    data=df_clean[df_clean["indicator"].isin(["NY.GDP.PCAP.CD", "EN.ATM.CO2E.PC"])],
    x="value",
    y="year",
    hue="indicator",
    style="country",
    s=100,
)
plt.title("Relación entre PIB per cápita (NY.GDP.PCAP.CD) y emisiones CO2 (EN.ATM.CO2E.PC) por país")
plt.xlabel("Valor")
plt.ylabel("Año")

""" Paso 6: Cargar resultados a base de datos SQL

Usa SQLite con SQLAlchemy para persistir datos:

- Base de datos: world_bank_analysis.db
- Recomendacion didactica: una tabla por indicador (ejemplo: indicator_gdp_per_capita, indicator_life_expectancy, etc.)

Flujo recomendado:

1. Crear engine con SQLAlchemy
2. Guardar cada DataFrame con to_sql(..., if_exists="replace")
3. Leer una muestra con pd.read_sql() para validar carga """

import sqlite3

# Paso 6: guardar resultados en SQLite usando sqlite3 directamente
db_path = "world_bank_analysis.db" #nombre de archivo de la base de datos SQLite
conn = sqlite3.connect(db_path) #conexión a la base de datos SQLite

for indicator in df_clean["indicator"].unique():
    table_name = "indicator_" + indicator.lower().replace(".", "_") #nombre de la tabla en la base de datos SQLite
    df_table = df_clean.loc[df_clean["indicator"] == indicator, ["country", "year", "value"]].copy() #filtrar el DataFrame para obtener solo las filas correspondientes al indicador actual, selecciona las columnas relevantes y crea una copia
    df_table.to_sql(table_name, conn, if_exists="replace", index=False) #guardar el DataFrame en la base de datos SQLite, reemplazando la tabla si ya existe y sin incluir el índice del DataFrame como columna en la tabla
    print(f"Guardada tabla {table_name} con {len(df_table)} filas")

# Validar la carga leyendo una muestra desde la base de datos
sample = pd.read_sql_query("SELECT * FROM indicator_sp_pop_totl LIMIT 5", conn)
print(sample)

conn.close() #cierrar la conexión a la base de datos SQLite
