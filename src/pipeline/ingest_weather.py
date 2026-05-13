import logging
import os
from datetime import datetime, timezone
import duckdb
import requests
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

CITIES = [
    "São Paulo",
    "Rio de Janeiro",
    "Curitiba",
    "Salvador",
    "Brasília",
]

DDL_RAW_WEATHER = """
CREATE TABLE IF NOT EXISTS raw_weather (
    city        VARCHAR NOT NULL,
    temp        DOUBLE,
    humidity    INTEGER,
    pressure    INTEGER,
    condition   VARCHAR,
    ingested_at TIMESTAMP NOT NULL
);
"""


def get_db_connection() -> duckdb.DuckDBPyConnection:
    db_path = os.getenv("DUCKDB_PATH", "data/weather.duckdb")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = duckdb.connect(db_path)
    conn.execute(DDL_RAW_WEATHER)
    return conn


def fetch_city_weather(city: str, api_key: str) -> dict | None:
    url = "http://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key, "units": "metric"}

    try:
        resp = requests.get(url, params=params, timeout=10)
    except requests.RequestException as exc:
        logger.error("Falha de rede ao consultar %s: %s", city, exc)
        return None

    if resp.status_code != 200:
        logger.warning(
            "API retornou %d para %s: %s",
            resp.status_code,
            city,
            resp.json().get("message", "sem detalhe"),
        )
        return None

    data = resp.json()
    return {
        "city": data["name"],
        "temp": data["main"]["temp"],
        "humidity": data["main"]["humidity"],
        "pressure": data["main"]["pressure"],
        "condition": data["weather"][0]["main"],
        "ingested_at": datetime.now(timezone.utc),
    }


def ingest(cities: list[str] | None = None) -> int:
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENWEATHER_API_KEY não configurada no .env")

    cities = cities or CITIES
    conn = get_db_connection()
    inserted = 0

    logger.info("Iniciando ingestão para %d cidades...", len(cities))

    for city in cities:
        record = fetch_city_weather(city, api_key)
        if record:
            conn.execute(
                "INSERT INTO raw_weather VALUES (?, ?, ?, ?, ?, ?)",
                list(record.values()),
            )
            inserted += 1
            logger.info(
                "  ✓ %-20s temp=%6.1f°C  humidity=%3d%%  pressure=%4dhPa",
                city,
                record["temp"],
                record["humidity"],
                record["pressure"],
            )
        else:
            logger.warning("  ✗ %-20s — pulada", city)

    conn.close()
    logger.info("Ingestão concluída: %d/%d cidades inseridas.", inserted, len(cities))
    return inserted


if __name__ == "__main__":
    ingest()
